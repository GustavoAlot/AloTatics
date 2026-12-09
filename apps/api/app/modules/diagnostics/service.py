import asyncio
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.analytics.service import build_dashboard, select_match_scope
from app.modules.diagnostics.context import DiagnosisContext, build_context, with_retrieval
from app.modules.diagnostics.prompt import PROMPT_ID, PROMPT_VERSION, SYSTEM_INSTRUCTION
from app.modules.diagnostics.repository import AnalysisRepository
from app.modules.diagnostics.retrieval import POLICY_VERSION, retrieve_study
from app.modules.diagnostics.schemas import (
    DiagnosisDraft,
    DiagnosisQuery,
    DiagnosisReport,
    DiagnosisState,
)
from app.modules.diagnostics.validation import validate_diagnosis
from app.modules.generation.capability import ai_capability
from app.modules.generation.ports import StructuredGenerationProvider
from app.modules.generation.repository import ExecutionRepository
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.knowledge.ports import KnowledgeRetriever
from app.modules.meta.schemas import MetaQuery
from app.modules.meta.service import MetaService
from app.modules.players.repository import MatchRepository


class DiagnosisService:
    def __init__(
        self,
        matches: MatchRepository,
        analyses: AnalysisRepository,
        executions: ExecutionRepository,
        provider: StructuredGenerationProvider,
        settings: Settings,
        lock: asyncio.Lock | None = None,
        knowledge: KnowledgeRetriever | None = None,
        meta: MetaService | None = None,
    ):
        self.matches = matches
        self.analyses = analyses
        self.executions = executions
        self.provider = provider
        self.settings = settings
        self.lock = lock if lock is not None else asyncio.Lock()
        self.knowledge = knowledge
        self.meta = meta

    def context(self, player_id: str, query: DiagnosisQuery) -> DiagnosisContext:
        player, matches, synced_at, _ = self.matches.load(player_id)
        dashboard = build_dashboard(
            player, matches, synced_at, query.limit, query.patch, query.set_number, query.queue_id
        )
        scope, _, _ = select_match_scope(matches, query.patch, query.set_number, query.queue_id)
        signature = (
            f"{POLICY_VERSION}:{self.knowledge.signature() if self.knowledge else 'unavailable'}"
        )
        reference = (
            self.meta.tool_report(dashboard.matches[0].set_number, query.patch, MetaQuery(top_k=3))
            if self.meta is not None and player.source == "riot" and dashboard.matches
            else None
        )
        return build_context(dashboard, query, self.settings, scope, signature, reference)

    def state(self, player_id: str, query: DiagnosisQuery) -> DiagnosisState:
        try:
            context = self.context(player_id, query)
        except AppError as error:
            if error.code != "ai_context_too_large":
                raise
            report = self.analyses.latest(player_id)
            return DiagnosisState(
                capability=ai_capability(self.settings),
                report=report,
                stale=report is not None,
                cached=report is not None,
                latest_execution=self.executions.latest_for_prompt(player_id, PROMPT_ID),
            )
        exact = self.analyses.latest(player_id, context.fingerprint)
        report = exact or self.analyses.latest(player_id)
        return DiagnosisState(
            capability=ai_capability(self.settings),
            report=report,
            stale=report is not None
            and (
                exact is None
                or (datetime.now(UTC) - report.created_at).total_seconds()
                >= self.settings.ai_cache_seconds
            ),
            cached=report is not None,
            latest_execution=self.executions.latest_for_prompt(player_id, PROMPT_ID),
        )

    async def generate(
        self, player_id: str, query: DiagnosisQuery, *, session_hash: str | None = None
    ) -> DiagnosisState:
        # One in-process generation at a time; reservations persist across restarts.
        if self.lock.locked():
            raise AppError(
                429,
                "ai_busy",
                "Já existe uma resposta de IA em geração. Aguarde e tente novamente.",
                5,
            )
        async with self.lock:
            context = await run_in_threadpool(self.context, player_id, query)
            cached = await run_in_threadpool(self.analyses.latest, player_id, context.fingerprint)
            if (
                cached
                and not query.refresh
                and (datetime.now(UTC) - cached.created_at).total_seconds()
                < self.settings.ai_cache_seconds
            ):
                return DiagnosisState(
                    capability=ai_capability(self.settings),
                    report=cached,
                    cached=True,
                    latest_execution=cached.execution,
                )
            capability = ai_capability(self.settings)
            if not capability.enabled:
                raise AppError(
                    503,
                    f"ai_{capability.reason}",
                    "A geração de IA está indisponível. Configure Gemini no backend. "
                    "As métricas continuam funcionando.",
                )
            if context.sample_size < 5:
                raise AppError(
                    422,
                    "ai_insufficient_data",
                    "Selecione pelo menos cinco partidas elegíveis para gerar um diagnóstico.",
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
                context_chars=len(context.payload),
                usage=TokenUsage(),
                finish_reason=None,
            )
            reservation = asyncio.create_task(
                run_in_threadpool(
                    self.executions.reserve,
                    player_id,
                    execution,
                    self.settings,
                    session_hash=session_hash,
                    input_manifest=context.manifest,
                )
            )
            reserved_at = perf_counter()
            try:
                await asyncio.shield(reservation)
            except asyncio.CancelledError:
                # Resolve the write before marking an actually reserved attempt interrupted.
                await reservation
                await asyncio.shield(
                    self.record_failure(
                        player_id,
                        execution,
                        AppError(503, "ai_interrupted", "A análise foi interrompida."),
                        reserved_at,
                    )
                )
                raise
            started = perf_counter()
            try:
                retrieval = await retrieve_study(self.knowledge, context, self.settings)
                context = with_retrieval(context, retrieval, self.settings)
                execution.context_chars = len(context.payload)
                checkpoint = asyncio.create_task(
                    run_in_threadpool(
                        self.executions.update_context, player_id, execution, context.manifest
                    )
                )
                try:
                    await asyncio.shield(checkpoint)
                except asyncio.CancelledError:
                    await checkpoint
                    raise
                async with asyncio.timeout(self.settings.ai_timeout_seconds):
                    result = await self.provider.generate(
                        SYSTEM_INSTRUCTION, context.payload, DiagnosisDraft.model_json_schema()
                    )
                execution.usage = result.usage
                execution.actual_model = result.actual_model
                execution.finish_reason = result.finish_reason
                if result.finish_reason == "MAX_TOKENS":
                    raise AppError(
                        502,
                        "ai_output_truncated",
                        "O modelo atingiu o limite de saída. "
                        "O diagnóstico incompleto não foi publicado.",
                    )
                if (
                    result.finish_reason not in {None, "STOP", "FINISH_REASON_UNSPECIFIED"}
                    or not result.text
                ):
                    raise AppError(
                        502, "ai_output_blocked", "O modelo não retornou um diagnóstico utilizável."
                    )
                diagnosis = validate_diagnosis(
                    result.text,
                    context.evidence,
                    context.exercises,
                    [
                        hit
                        for hit in retrieval.result.hits
                        if hit.id in retrieval.included_source_ids
                    ],
                )
            except asyncio.CancelledError:
                interrupted = AppError(503, "ai_interrupted", "A análise foi interrompida.")
                await asyncio.shield(
                    self.record_failure(player_id, execution, interrupted, started)
                )
                raise
            except TimeoutError:
                timeout_error = AppError(
                    504,
                    "ai_timeout",
                    "A geração demorou demais. O último diagnóstico válido foi preservado.",
                )
                await self.record_failure(player_id, execution, timeout_error, started)
                raise timeout_error from None
            except AppError as known_error:
                await self.record_failure(player_id, execution, known_error, started)
                raise
            except Exception:
                unknown_error = AppError(
                    503,
                    "ai_provider_error",
                    "Não foi possível concluir a geração. "
                    "O último diagnóstico válido foi preservado.",
                )
                await self.record_failure(player_id, execution, unknown_error, started)
                raise unknown_error from None
            execution.status = "success"
            execution.latency_ms = max(0, round((perf_counter() - started) * 1000))
            report = DiagnosisReport(
                id=str(uuid4()),
                player_id=player_id,
                source=context.source,
                created_at=datetime.now(UTC),
                sample_size=context.sample_size,
                filters=query,
                diagnosis=diagnosis,
                evidence=context.evidence,
                execution=execution,
                limitations=context.limitations,
                retrieval=context.retrieval,
                meta_reference=context.meta_reference,
                citations=[
                    hit for hit in retrieval.result.hits if hit.id in diagnosis.cited_source_ids()
                ],
            )
            publication = asyncio.create_task(
                run_in_threadpool(self.analyses.save, report, context.fingerprint)
            )
            try:
                # Shield publication: a disconnect must not leave a half-published report.
                await asyncio.shield(publication)
            except asyncio.CancelledError:
                # Finish the already-started atomic write before propagating cancellation.
                try:
                    await publication
                except Exception:
                    await self.record_failure(
                        player_id,
                        execution,
                        AppError(503, "ai_publication_failed", "Falha ao salvar a análise."),
                        started,
                    )
                raise
            except Exception:
                failure = AppError(
                    503,
                    "ai_publication_failed",
                    "Não foi possível salvar a análise. O relatório anterior foi preservado.",
                )
                await self.record_failure(player_id, execution, failure, started)
                raise failure from None
            return DiagnosisState(capability=capability, report=report, latest_execution=execution)

    async def record_failure(
        self, player_id: str, execution: AIExecution, error: AppError, started: float
    ) -> None:
        execution.status = "failed"
        execution.error_code = error.code
        execution.latency_ms = max(0, round((perf_counter() - started) * 1000))
        await run_in_threadpool(self.executions.complete, player_id, execution, error.retry_after)
