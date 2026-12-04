import asyncio
import json
import re
from datetime import UTC, datetime
from time import perf_counter
from typing import Any
from uuid import uuid4

from google.genai import types
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.analytics.lineage import input_manifest
from app.modules.analytics.schemas import Dashboard
from app.modules.analytics.service import build_dashboard, select_match_scope
from app.modules.coach.prompt import PROMPT_ID, PROMPT_VERSION, SYSTEM_INSTRUCTION
from app.modules.coach.repository import ConversationRepository
from app.modules.coach.schemas import (
    CoachAnswer,
    CoachMessage,
    CoachTurn,
    Conversation,
    ConversationCreate,
    ConversationDetail,
)
from app.modules.coach.tools import declarations, execute_tool
from app.modules.generation.capability import ai_capability
from app.modules.generation.ports import CoachGenerationProvider
from app.modules.generation.repository import ExecutionRepository
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.knowledge.schemas import SearchResult
from app.modules.knowledge.service import KnowledgeService
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import Match


def validate_answer(arguments: dict[str, Any], turn: CoachTurn) -> CoachAnswer:
    try:
        answer = CoachAnswer.model_validate(arguments)
    except ValidationError:
        raise AppError(
            502, "coach_invalid_answer", "O modelo retornou uma resposta inválida."
        ) from None
    successful = {tool.id for tool in turn.tool_executions if tool.status == "success"}
    retrieved = {}
    for tool in turn.tool_executions:
        if tool.name == "search_knowledge" and tool.status == "success":
            result = SearchResult.model_validate(tool.result.get("data"))
            if not result.hits:
                successful.discard(tool.id)
            if tool.id in answer.evidence_ids:
                retrieved.update({hit.id: hit for hit in result.hits})
    if (
        any(reference not in successful for reference in answer.evidence_ids)
        or (answer.evidence_status == "grounded" and not answer.evidence_ids)
        or re.search(r"https?://|www\.", answer.model_dump_json(), re.IGNORECASE)
        or any(source_id not in retrieved for source_id in answer.source_ids)
        or (bool(retrieved) and not answer.source_ids and answer.evidence_status == "grounded")
    ):
        raise AppError(
            502, "coach_invalid_evidence", "A resposta não passou na validação de evidências."
        )
    turn.citations = [retrieved[source_id] for source_id in dict.fromkeys(answer.source_ids)]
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
    ):
        self.matches = matches
        self.conversations = conversations
        self.executions = executions
        self.provider = provider
        self.settings = settings
        self.lock = lock
        self.knowledge = knowledge

    def dashboard(self, player_id: str, query: ConversationCreate) -> Dashboard:
        return self.snapshot(player_id, query)[0]

    def snapshot(self, player_id: str, query: ConversationCreate) -> tuple[Dashboard, list[Match]]:
        player, matches, synced_at, _ = self.matches.load(player_id)
        filters = query.filters
        dashboard = build_dashboard(
            player,
            matches,
            synced_at,
            filters.limit,
            filters.patch,
            filters.set_number,
            filters.queue_id,
        )
        scope, _, _ = select_match_scope(
            matches, filters.patch, filters.set_number, filters.queue_id
        )
        return dashboard, scope[: filters.limit * 2]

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
            previous[-self.settings.coach_max_history_turns :]
            if self.settings.coach_max_history_turns
            else []
        )
        while True:
            payload = {
                "scope": {
                    "source": detail.conversation.source,
                    "filters": detail.conversation.filters.model_dump(mode="json"),
                    "match_count": dashboard.metrics.match_count,
                },
                "untrusted_conversation_memory": [
                    {"question": old.message, "answer": old.answer.answer if old.answer else ""}
                    for old in history
                ],
                "question": turn.message,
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
    def context_chars(contents: list[types.Content]) -> int:
        return (
            len(SYSTEM_INSTRUCTION)
            + len(json.dumps(declarations(), ensure_ascii=False))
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
            dashboard, scope = await run_in_threadpool(
                self.snapshot, player_id, ConversationCreate(filters=detail.conversation.filters)
            )
            turn = CoachTurn(
                id=str(uuid4()),
                request_id=message.request_id,
                message=message.message,
                status="running",
                created_at=datetime.now(UTC),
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
                        conversation.filters.limit,
                        context=[
                            item.model_dump(mode="json", exclude_none=True) for item in contents
                        ],
                        instruction=SYSTEM_INSTRUCTION,
                        schema=declarations(),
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
            await run_in_threadpool(self.conversations.save_turn, conversation, turn)
            return turn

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
        for index in range(self.settings.coach_max_model_calls):
            chars = self.context_chars(contents)
            if chars > self.settings.coach_max_context_chars:
                raise AppError(
                    422, "coach_context_limit", "O contexto atingiu o limite desta resposta."
                )
            final_only = index == self.settings.coach_max_model_calls - 1 or (
                len(turn.tool_executions) >= self.settings.coach_max_tool_calls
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
                input_manifest=manifest,
            )
            turn.executions.append(execution)
            await run_in_threadpool(self.conversations.save_turn, conversation, turn)
            started = perf_counter()
            try:
                async with asyncio.timeout(self.settings.ai_timeout_seconds):
                    result = await self.provider.step(
                        SYSTEM_INSTRUCTION, contents, declarations(), final_only=final_only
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
                if final_calls:
                    if len(calls) != 1:
                        raise AppError(
                            502,
                            "coach_invalid_calls",
                            "A resposta final deve vir após as consultas.",
                        )
                    turn.answer = validate_answer(final_calls[0].args or {}, turn)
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
                        )
                        turn.tool_executions.append(tool)
                        responses.append(
                            types.Part(
                                function_response=types.FunctionResponse(
                                    name=call.name, id=call.id, response=tool.result
                                )
                            )
                        )
                    # generateContent accepts user/model roles; tool results are user content.
                    contents.append(types.Content(role="user", parts=responses))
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
