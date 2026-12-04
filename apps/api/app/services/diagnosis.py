import asyncio
from datetime import UTC, datetime
from time import perf_counter
from typing import Literal
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from app.ai.context import DiagnosisContext, build_context
from app.ai.prompts.diagnosis_v1 import PROMPT_ID, PROMPT_VERSION, SYSTEM_INSTRUCTION
from app.ai.providers.gemini import StructuredGenerationProvider
from app.ai.validation import validate_diagnosis
from app.core.config import Settings
from app.core.errors import AppError
from app.repositories.analyses import AnalysisRepository
from app.repositories.matches import MatchRepository
from app.schemas.diagnosis import (
    AICapability,
    AIExecution,
    Diagnosis,
    DiagnosisQuery,
    DiagnosisReport,
    DiagnosisState,
    TokenUsage,
)
from app.services.performance import build_dashboard, select_match_scope


def ai_capability(settings: Settings) -> AICapability:
    reason: Literal["ready", "disabled", "missing_key", "missing_model", "private_only"] = "ready"
    if settings.app_env == "production":
        reason = "private_only"
    elif not settings.enable_ai_generation:
        reason = "disabled"
    elif not settings.gemini_api_key.get_secret_value().strip():
        reason = "missing_key"
    elif not settings.gemini_chat_model:
        reason = "missing_model"
    return AICapability(
        enabled=reason == "ready",
        reason=reason,
        model=settings.gemini_chat_model or None,
        max_calls_per_24h=settings.ai_max_calls_per_24h,
    )


class DiagnosisService:
    def __init__(
        self,
        matches: MatchRepository,
        analyses: AnalysisRepository,
        provider: StructuredGenerationProvider,
        settings: Settings,
        lock: asyncio.Lock | None = None,
    ):
        self.matches = matches
        self.analyses = analyses
        self.provider = provider
        self.settings = settings
        self.lock = lock if lock is not None else asyncio.Lock()

    def context(self, player_id: str, query: DiagnosisQuery) -> DiagnosisContext:
        player, matches, synced_at, _ = self.matches.load(player_id)
        dashboard = build_dashboard(
            player, matches, synced_at, query.limit, query.patch, query.set_number, query.queue_id
        )
        scope, _, _ = select_match_scope(matches, query.patch, query.set_number, query.queue_id)
        return build_context(dashboard, query, self.settings, scope)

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
                latest_execution=self.analyses.latest_execution(player_id),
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
            latest_execution=self.analyses.latest_execution(player_id),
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
                    self.analyses.reserve,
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
                async with asyncio.timeout(self.settings.ai_timeout_seconds):
                    result = await self.provider.generate(
                        SYSTEM_INSTRUCTION, context.payload, Diagnosis.model_json_schema()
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
                diagnosis = validate_diagnosis(result.text, context.evidence)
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
        await run_in_threadpool(self.analyses.complete, player_id, execution, error.retry_after)
