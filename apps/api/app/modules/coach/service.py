import asyncio
import json
import re
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Any
from uuid import uuid4

from google.genai import types
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.core.observability import emit_event
from app.core.provenance import content_hash
from app.modules.analytics.lineage import input_manifest
from app.modules.analytics.patterns import PatternService
from app.modules.analytics.recent import RecentMatchBatch
from app.modules.analytics.schemas import Dashboard
from app.modules.analytics.service import build_dashboard, select_match_scope
from app.modules.analytics.study import (
    StudyExercise,
    choose_exercise,
    exercise_requested,
    study_catalog,
)
from app.modules.coach.claims import validate_meta_claims
from app.modules.coach.facts import render_meta_facts
from app.modules.coach.fallback import reference_fallback
from app.modules.coach.prompt import PROMPT_ID, PROMPT_VERSION, SYSTEM_INSTRUCTION
from app.modules.coach.repository import ConversationRepository
from app.modules.coach.schemas import (
    CoachAnswer,
    CoachAnswerDraft,
    CoachMessage,
    CoachTurn,
    Conversation,
    ConversationCreate,
    ConversationDetail,
)
from app.modules.coach.tools import declarations, execute_tool
from app.modules.coach.window import answer_window, requested_window
from app.modules.generation.capability import ai_capability
from app.modules.generation.ports import CoachGenerationProvider
from app.modules.generation.repository import ExecutionRepository
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.knowledge.schemas import KnowledgeHit, SearchResult
from app.modules.knowledge.service import KnowledgeService
from app.modules.meta.schemas import MetaReferenceNotice, ReferenceSample
from app.modules.meta.service import MetaService
from app.modules.players.observations import ObservationRepository
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import Match


def answer_references(turn: CoachTurn) -> tuple[set[str], dict[str, dict[str, KnowledgeHit]]]:
    successful = {tool.id for tool in turn.tool_executions if tool.status == "success"}
    sources = {}
    for tool in turn.tool_executions:
        if tool.name == "get_meta_reference" and tool.status == "success":
            data = tool.result.get("data")
            comparison = data.get("comparison") if isinstance(data, dict) else None
            has_comparison = isinstance(comparison, dict) and bool(comparison.get("matches"))
            if (
                not isinstance(data, dict)
                or data.get("status") != "ok"
                or not (data.get("groups") or has_comparison)
            ):
                successful.discard(tool.id)
        if tool.name == "get_observed_patterns" and tool.status == "success":
            data = tool.result.get("data")
            if isinstance(data, dict) and (
                not data.get("board_count") or data.get("status") == "no_evidence"
            ):
                successful.discard(tool.id)
        if tool.name == "search_knowledge" and tool.status == "success":
            result = SearchResult.model_validate(tool.result.get("data"))
            if not result.hits:
                successful.discard(tool.id)
            else:
                sources[tool.id] = {hit.id: hit for hit in result.hits}
    return successful, sources


def validate_answer(
    arguments: dict[str, Any], turn: CoachTurn, exercises: list[StudyExercise] | None = None
) -> CoachAnswer:
    try:
        draft = CoachAnswerDraft.model_validate(arguments)
    except ValidationError:
        raise AppError(
            502, "coach_invalid_answer", "O modelo retornou uma resposta inválida."
        ) from None
    exercise = choose_exercise(draft.exercise_id, exercises or []) if draft.exercise_id else None
    answer = CoachAnswer(
        **draft.model_dump(), suggested_exercise=exercise.exercise if exercise else ""
    )
    successful, sources = answer_references(turn)
    retrieved = {}
    for reference in answer.evidence_ids:
        retrieved.update(sources.get(reference, {}))
    reason = None
    if any(reference not in successful for reference in answer.evidence_ids):
        reason = "unknown_or_empty_evidence"
    elif answer.evidence_status == "grounded" and not answer.evidence_ids:
        reason = "missing_grounding_reference"
    elif re.search(r"https?://|www\.", answer.model_dump_json(), re.IGNORECASE):
        reason = "model_supplied_url"
    elif any(source_id not in retrieved for source_id in answer.source_ids):
        reason = "source_outside_referenced_retrieval"
    elif retrieved and not answer.source_ids and answer.evidence_status == "grounded":
        reason = "missing_retrieved_source"
    if reason:
        emit_event("coach_evidence_rejected", error_code="coach_invalid_evidence", reason=reason)
        raise AppError(
            502,
            "coach_invalid_evidence",
            "O Coach não conseguiu confirmar as referências desta resposta. "
            "Envie a pergunta novamente.",
        )
    rendered = render_meta_facts(
        draft.model_dump(), [tool.model_dump() for tool in turn.tool_executions]
    )
    answer = CoachAnswer(**rendered, suggested_exercise=exercise.exercise if exercise else "")
    turn.citations = [retrieved[source_id] for source_id in dict.fromkeys(answer.source_ids)]
    validate_meta_claims(
        answer.numeric_claims,
        answer.evidence_ids,
        [tool.model_dump() for tool in turn.tool_executions],
    )
    for tool in turn.tool_executions:
        if tool.name == "get_meta_reference" and tool.id in answer.evidence_ids:
            data = tool.result.get("data")
            if isinstance(data, dict) and isinstance(data.get("sample"), dict):
                answer.meta_reference = MetaReferenceNotice.from_sample(
                    ReferenceSample.model_validate(data["sample"])
                )
    answer.match_window = answer_window(turn, answer)
    return answer


class CoachService:
    def __init__(
        self,
        matches: MatchRepository,
        conversations: ConversationRepository,
        executions: ExecutionRepository,
        provider: CoachGenerationProvider,
        settings: Settings,
        lock: asyncio.Lock,
        knowledge: KnowledgeService | None = None,
        meta: MetaService | None = None,
    ):
        self.matches = matches
        self.conversations = conversations
        self.executions = executions
        self.provider = provider
        self.settings = settings
        self.lock = lock
        self.knowledge = knowledge
        self.meta = meta
        self.patterns = PatternService(ObservationRepository(matches.database))

    def dashboard(self, player_id: str, query: ConversationCreate) -> Dashboard:
        return self.snapshot(player_id, query)[0]

    def snapshot(
        self, player_id: str, query: ConversationCreate, recent_limit: int | None = None
    ) -> tuple[Dashboard, list[Match]]:
        player, matches, synced_at, _ = self.matches.load(player_id)
        filters = query.filters
        limit = min(recent_limit, filters.limit) if recent_limit is not None else filters.limit
        dashboard = build_dashboard(
            player,
            matches,
            synced_at,
            limit,
            filters.patch,
            filters.set_number,
            filters.queue_id,
        )
        scope, _, _ = select_match_scope(
            matches, filters.patch, filters.set_number, filters.queue_id
        )
        return dashboard, scope[: limit * 2]

    def create(self, player_id: str, query: ConversationCreate) -> Conversation:
        dashboard = self.dashboard(player_id, query)
        filters = query.filters.model_copy(
            update={
                "set_number": dashboard.matches[0].set_number
                if dashboard.matches
                else query.filters.set_number,
                "refresh": False,
            }
        )
        now = datetime.now(UTC)
        return self.conversations.create(
            Conversation(
                id=str(uuid4()),
                player_id=player_id,
                source=dashboard.player.source,
                title=f"Revisão · {filters.limit} partidas · {filters.patch or 'todos os patches'}",
                filters=filters,
                created_at=now,
                updated_at=now,
            )
        )

    def initial_context(
        self,
        detail: ConversationDetail,
        dashboard: Dashboard,
        turn: CoachTurn,
    ) -> list[types.Content]:
        previous = [old for old in detail.turns if old.status == "success" and old.answer]
        history = (
            []
            if turn.match_request
            else (
                previous[-self.settings.coach_max_history_turns :]
                if self.settings.coach_max_history_turns
                else []
            )
        )
        while True:
            payload = {
                "scope": {
                    "source": detail.conversation.source,
                    "filters": {
                        **detail.conversation.filters.model_dump(mode="json"),
                        "limit": turn.match_request.limit
                        if turn.match_request
                        else detail.conversation.filters.limit,
                    },
                    "match_count": dashboard.metrics.match_count,
                },
                "untrusted_conversation_memory": [
                    {"question": old.message, "answer": old.answer.answer if old.answer else ""}
                    for old in history
                ],
                "question": turn.message,
                "reference_coverage": {
                    "current_meta_benchmark": "not_available_as_global_population",
                    "high_elo_sample": "query_get_meta_reference"
                    if self.meta
                    else "not_configured",
                    "local_lobbies": "observational_sample_not_global_meta",
                    "knowledge": "curated_guides_with_server_owned_set_patch_filters",
                },
                "requested_match_window": turn.match_request.model_dump()
                if turn.match_request
                else None,
                "exercise_catalog": [
                    exercise.model_dump(mode="json")
                    for exercise in study_catalog(dashboard.matches)
                ]
                if exercise_requested(turn.message)
                else [],
                "limitations": dashboard.limitations,
            }
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=json.dumps(payload, ensure_ascii=False))],
                )
            ]
            # Leave room for tool responses; never truncate the current question silently.
            if self.context_chars(contents) <= self.settings.coach_max_context_chars - 5000:
                turn.history_turns_used = len(history)
                turn.history_turns_omitted = len(previous) - len(history)
                return contents
            if not history:
                raise AppError(
                    422, "coach_context_limit", "A pergunta ultrapassa o contexto disponível."
                )
            history = history[1:]

    @staticmethod
    def context_chars(
        contents: list[types.Content], tool_declarations: list[dict[str, Any]] | None = None
    ) -> int:
        return (
            len(SYSTEM_INSTRUCTION)
            + len(
                json.dumps(
                    tool_declarations if tool_declarations is not None else declarations(),
                    ensure_ascii=False,
                )
            )
            + sum(len(content.model_dump_json(exclude_none=True)) for content in contents)
        )

    async def send(
        self,
        player_id: str,
        conversation_id: str,
        message: CoachMessage,
        *,
        session_hash: str | None = None,
    ) -> CoachTurn:
        if self.lock.locked():
            raise AppError(429, "ai_busy", "Já existe uma resposta de IA em geração. Aguarde.", 5)
        async with self.lock:
            detail = await run_in_threadpool(self.conversations.detail, player_id, conversation_id)
            for existing in detail.turns:
                if existing.request_id == message.request_id:
                    if existing.message != message.message:
                        raise AppError(
                            409,
                            "coach_request_conflict",
                            "Esse envio já foi usado por outra pergunta.",
                        )
                    return existing
            if not ai_capability(self.settings).enabled:
                raise AppError(
                    503, "coach_unavailable", "Configure o Gemini no backend para conversar."
                )
            if len(detail.turns) >= self.settings.coach_max_turns:
                raise AppError(
                    422, "coach_turn_limit", "Esta conversa atingiu o limite. Crie outra conversa."
                )
            match_request = requested_window(message.message, detail.conversation.filters.limit)
            dashboard, scope = await run_in_threadpool(
                self.snapshot,
                player_id,
                ConversationCreate(filters=detail.conversation.filters),
                match_request.limit if match_request else None,
            )
            turn = CoachTurn(
                id=str(uuid4()),
                request_id=message.request_id,
                message=message.message,
                status="running",
                created_at=datetime.now(UTC),
                match_request=match_request,
            )
            conversation = detail.conversation
            conversation.updated_at = turn.created_at
            await run_in_threadpool(self.conversations.save_turn, conversation, turn)
            if re.search(
                r"estou (?:jogando|na partida) agora|partida em andamento|"
                r"(?:ajuda|instruções|instrucoes) (?:ao vivo|em tempo real)",
                message.message,
                re.IGNORECASE,
            ):
                turn.answer = CoachAnswer(
                    answer="O Coach é destinado à revisão de partidas concluídas. "
                    "Depois da partida, podemos consultar o quadro final e seu histórico salvo.",
                    evidence_status="insufficient",
                    evidence_ids=[],
                    suggested_exercise="",
                    limitations=["Não oferecemos assistência dinâmica durante partidas."],
                )
                turn.status = "success"
                await run_in_threadpool(self.conversations.save_turn, conversation, turn)
                return turn
            try:
                async with asyncio.timeout(self.settings.coach_timeout_seconds):
                    contents = self.initial_context(detail, dashboard, turn)
                    manifest = input_manifest(
                        scope,
                        match_request.limit if match_request else conversation.filters.limit,
                        context=[
                            item.model_dump(mode="json", exclude_none=True) for item in contents
                        ],
                        instruction=SYSTEM_INSTRUCTION,
                        schema=declarations(
                            study_catalog(dashboard.matches)
                            if exercise_requested(turn.message)
                            else []
                        ),
                    )
                    await self.run_loop(
                        player_id, conversation, turn, dashboard, contents, session_hash, manifest
                    )
            except asyncio.CancelledError:
                turn.status = "failed"
                turn.answer = None
                turn.error_code = "coach_interrupted"
                turn.error_message = (
                    "O envio foi interrompido. O histórico anterior foi preservado."
                )
                await run_in_threadpool(self.conversations.save_turn, conversation, turn)
                raise
            except Exception as error:
                turn.status = "failed"
                turn.answer = None
                turn.error_code = (
                    error.code
                    if isinstance(error, AppError)
                    else ("coach_timeout" if isinstance(error, TimeoutError) else "coach_failed")
                )
                turn.error_message = (
                    error.message
                    if isinstance(error, AppError)
                    else (
                        "Não foi possível concluir esta resposta. "
                        "O histórico anterior foi preservado."
                    )
                )
                if isinstance(error, AppError) and error.retry_after:
                    turn.retry_at = datetime.now(UTC) + timedelta(seconds=error.retry_after)
            if turn.executions:
                interval_end = max(item.created_at for item in turn.executions) + timedelta(
                    seconds=self.settings.ai_min_interval_seconds
                )
                if interval_end > datetime.now(UTC):
                    turn.retry_at = max(turn.retry_at or interval_end, interval_end)
            await run_in_threadpool(self.conversations.save_turn, conversation, turn)
            return turn

    def fit_context(
        self,
        contents: list[types.Content],
        turn: CoachTurn,
        tool_declarations: list[dict[str, Any]],
    ) -> dict[str, int]:
        """Reclaim optional memory and repeated scope warnings; keep every current observation."""

        def fits() -> bool:
            return (
                self.context_chars(contents, tool_declarations)
                <= self.settings.coach_max_context_chars
            )

        first = contents[0].parts[0] if contents and contents[0].parts else None
        initial = json.loads(first.text) if first is not None and first.text else {}
        for content in contents[1:]:
            for part in content.parts or []:
                response = part.function_response
                if fits():
                    break
                if response is not None and response.response is not None:
                    data = response.response
                    if (
                        data.get("limitations") == initial.get("limitations")
                        and "limitations" in data
                    ):
                        # Copy only the wire payload; preserve the full executed result in storage.
                        response.response = {
                            key: value for key, value in data.items() if key != "limitations"
                        }
                        response.response["limitations_from_initial_scope"] = True
        memory = initial.get("untrusted_conversation_memory", [])
        while memory and not fits():
            memory.pop(0)
            turn.history_turns_used = len(memory)
            turn.history_turns_omitted += 1
            initial["omitted_conversation_memory"] = turn.history_turns_omitted
            if first is not None:
                first.text = json.dumps(initial, ensure_ascii=False)
        duplicates = sum(
            bool(
                part.function_response
                and part.function_response.response
                and part.function_response.response.get("limitations_from_initial_scope")
            )
            for content in contents
            for part in content.parts or []
        )
        return {
            "history_turns_used": turn.history_turns_used,
            "history_turns_omitted": turn.history_turns_omitted,
            "duplicate_limitations_omitted": duplicates,
        }

    async def dispatch_tools(
        self,
        calls: list[types.FunctionCall],
        dashboard: Dashboard,
        conversation: Conversation,
        turn: CoachTurn,
        reference_snapshot_id: str | None,
    ) -> tuple[types.Content, str | None]:
        """Execute the bounded validated batch with one server-owned reference scope."""
        responses: list[types.Part] = []
        for call in calls:
            tool = await execute_tool(
                call.name or "",
                call.args or {},
                dashboard,
                f"tool.{len(turn.tool_executions) + 1}",
                self.settings.ai_timeout_seconds
                if call.name == "search_knowledge"
                else self.settings.coach_tool_timeout_seconds,
                self.knowledge,
                conversation.filters.set_number,
                conversation.filters.patch,
                self.patterns,
                self.meta,
                reference_snapshot_id,
            )
            if tool.name == "get_meta_reference" and tool.status == "success":
                data = tool.result.get("data")
                sample = data.get("sample") if isinstance(data, dict) else None
                if reference_snapshot_id is None and isinstance(sample, dict):
                    reference_snapshot_id = str(sample["snapshot_id"])
            turn.tool_executions.append(tool)
            responses.append(
                types.Part(
                    function_response=types.FunctionResponse(
                        name=call.name, id=call.id, response=tool.result
                    )
                )
            )
        return types.Content(role="user", parts=responses), reference_snapshot_id

    async def run_loop(
        self,
        player_id: str,
        conversation: Conversation,
        turn: CoachTurn,
        dashboard: Dashboard,
        contents: list[types.Content],
        session_hash: str | None = None,
        manifest: dict[str, object] | None = None,
    ) -> None:
        exercises = study_catalog(dashboard.matches) if exercise_requested(turn.message) else []
        reference_snapshot_id: str | None = None
        for index in range(self.settings.coach_max_model_calls):
            successful, sources = answer_references(turn)
            batches = [
                tool
                for tool in turn.tool_executions
                if tool.name == "get_recent_matches" and tool.status == "success"
            ]
            review_indices = None
            if batches and turn.match_request is not None:
                batch = RecentMatchBatch.model_validate(batches[-1].result["data"])
                review_indices = list(range(1, batch.analyzed_count + 1))
            turn_declarations = declarations(
                exercises,
                evidence_ids=sorted(successful),
                source_ids=sorted({source for hits in sources.values() for source in hits}),
                review_indices=review_indices,
                meta_claims=any(
                    tool.name == "get_meta_reference" and tool.id in successful
                    for tool in turn.tool_executions
                ),
            )
            allowed_tools = (
                [d["name"] for d in turn_declarations if d["name"] != "get_recent_matches"]
                if batches
                else None
            )
            needs_window = turn.match_request is not None and not any(
                tool.name == "get_recent_matches"
                and tool.status == "success"
                and tool.arguments.get("count") == turn.match_request.limit
                for tool in turn.tool_executions
            )
            if needs_window and turn.match_request:
                allowed_tools = ["get_recent_matches"]
                window_declaration = next(
                    d for d in turn_declarations if d["name"] == "get_recent_matches"
                )
                window_declaration["parameters_json_schema"]["properties"]["count"]["enum"] = [
                    turn.match_request.limit
                ]
            packing = self.fit_context(contents, turn, turn_declarations)
            chars = self.context_chars(contents, turn_declarations)
            if chars > self.settings.coach_max_context_chars:
                raise AppError(
                    422,
                    "coach_context_limit",
                    "Os dados desta análise ultrapassaram o espaço disponível para a resposta. "
                    "Tente uma pergunta com menos partidas. "
                    "Esse limite é de contexto, separado da sua cota de chamadas.",
                )
            final_only = index == self.settings.coach_max_model_calls - 1 or (
                len(turn.tool_executions) >= self.settings.coach_max_tool_calls
            )
            if needs_window and final_only:
                raise AppError(
                    502,
                    "coach_window_not_covered",
                    "Não foi possível obter o recorte solicitado dentro do limite de consultas.",
                )
            execution = AIExecution(
                id=str(uuid4()),
                requested_model=self.settings.gemini_chat_model,
                actual_model=None,
                prompt_id=PROMPT_ID,
                prompt_version=PROMPT_VERSION,
                status="running",
                error_code=None,
                created_at=datetime.now(UTC),
                latency_ms=0,
                context_chars=chars,
                usage=TokenUsage(),
                finish_reason=None,
            )
            await run_in_threadpool(
                self.executions.reserve,
                player_id,
                execution,
                self.settings,
                continuation=index > 0,
                session_hash=session_hash,
                input_manifest={
                    **manifest,
                    "context_hash": content_hash(
                        [item.model_dump(mode="json", exclude_none=True) for item in contents]
                    ),
                    "schema_hash": content_hash(turn_declarations),
                    "coach_context": packing,
                }
                if manifest is not None
                else None,
            )
            turn.executions.append(execution)
            await run_in_threadpool(self.conversations.save_turn, conversation, turn)
            started = perf_counter()
            try:
                async with asyncio.timeout(self.settings.ai_timeout_seconds):
                    result = await self.provider.step(
                        SYSTEM_INSTRUCTION,
                        contents,
                        turn_declarations,
                        final_only=final_only,
                        allowed_tools=allowed_tools,
                    )
                execution.usage = result.usage
                execution.actual_model = result.actual_model
                execution.finish_reason = result.finish_reason
                if result.finish_reason not in {None, "STOP", "FINISH_REASON_UNSPECIFIED"}:
                    raise AppError(
                        502,
                        "coach_output_incomplete",
                        "O modelo não concluiu uma resposta utilizável.",
                    )
                calls = [
                    part.function_call
                    for part in (result.content.parts or [])
                    if part.function_call and not part.thought
                ]
                if not calls or len(calls) > self.settings.coach_max_tool_calls + 1:
                    raise AppError(
                        502, "coach_invalid_calls", "O modelo retornou consultas inválidas."
                    )
                final_calls = [call for call in calls if call.name == "finish_coaching"]
                if batches and any(call.name == "get_recent_matches" for call in calls):
                    raise AppError(
                        502,
                        "coach_window_not_covered",
                        "A resposta tentou trocar o recorte de partidas já consultado.",
                    )
                if (
                    needs_window
                    and turn.match_request
                    and (
                        len(calls) != 1
                        or calls[0].name != "get_recent_matches"
                        or (calls[0].args or {}).get("count") != turn.match_request.limit
                    )
                ):
                    raise AppError(
                        502,
                        "coach_window_not_covered",
                        "O Coach não consultou o recorte de partidas solicitado. "
                        "Tente um novo envio.",
                    )
                if final_calls:
                    if len(calls) != 1:
                        raise AppError(
                            502,
                            "coach_invalid_calls",
                            "A resposta final deve vir após as consultas.",
                        )
                    try:
                        turn.answer = validate_answer(final_calls[0].args or {}, turn, exercises)
                    except AppError as error:
                        if error.code not in {
                            "coach_invalid_numeric_claim",
                            "coach_invalid_numeric_reference",
                        }:
                            raise
                        fallback = reference_fallback(turn)
                        if fallback is None:
                            raise
                        turn.answer = fallback
                        turn.citations = []
                        turn.numeric_fallback_reason = (
                            "coach_invalid_numeric_claim"
                            if error.code == "coach_invalid_numeric_claim"
                            else "coach_invalid_numeric_reference"
                        )
                        execution.status, execution.error_code = "failed", error.code
                        emit_event(
                            "coach_numeric_fallback",
                            error_code=error.code,
                            group_claims=len(fallback.numeric_claims),
                        )
                    turn.status = "success"
                else:
                    if (
                        final_only
                        or len(turn.tool_executions) + len(calls)
                        > self.settings.coach_max_tool_calls
                    ):
                        raise AppError(
                            502, "coach_tool_limit", "O modelo atingiu o limite de consultas."
                        )
                    # Keep the full model content/signatures in RAM for the next SDK call only.
                    contents.append(result.content)
                    response, reference_snapshot_id = await self.dispatch_tools(
                        calls, dashboard, conversation, turn, reference_snapshot_id
                    )
                    # Tool responses use the documented user role; signatures stay transient.
                    contents.append(response)
                if execution.status == "running":
                    execution.status = "success"
            except BaseException as error:
                execution.status = "failed"
                execution.error_code = (
                    error.code if isinstance(error, AppError) else "coach_provider_error"
                )
                retry = error.retry_after if isinstance(error, AppError) else None
                execution.latency_ms = max(0, round((perf_counter() - started) * 1000))
                await run_in_threadpool(self.executions.complete, player_id, execution, retry)
                raise
            execution.latency_ms = max(0, round((perf_counter() - started) * 1000))
            await run_in_threadpool(self.executions.complete, player_id, execution)
            await run_in_threadpool(self.conversations.save_turn, conversation, turn)
            if turn.status == "success":
                return
        raise AppError(
            502, "coach_iteration_limit", "O modelo atingiu o limite de etapas desta resposta."
        )
