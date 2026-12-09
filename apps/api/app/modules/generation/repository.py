import math
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.core.config import Settings
from app.core.errors import AppError
from app.core.observability import bind_execution, emit_event
from app.core.observability import request_id as current_request_id
from app.infrastructure.database import Database
from app.modules.generation.models import AIExecutionRow
from app.modules.generation.schemas import AIExecution


class ExecutionRepository:
    def __init__(self, database: Database):
        self.database = database

    def latest_for_prompt(self, player_id: str, prompt_id: str) -> AIExecution | None:
        with self.database.sessions() as session:
            row = session.scalar(
                select(AIExecutionRow)
                .where(AIExecutionRow.player_id == player_id)
                .where(AIExecutionRow.payload["prompt_id"].as_string() == prompt_id)
                .order_by(AIExecutionRow.created_at.desc())
                .limit(1)
            )
            return AIExecution.model_validate(row.payload) if row else None

    def recover_interrupted(self) -> None:
        """Reconcile abandoned reservations, including Coach attempts not yet linked to a turn."""
        with self.database.sessions.begin() as session:
            rows = session.scalars(
                select(AIExecutionRow).where(
                    AIExecutionRow.payload["status"].as_string() == "running",
                )
            )
            for row in rows:
                execution = AIExecution.model_validate(row.payload)
                execution.status = "failed"
                execution.error_code = "ai_interrupted"
                row.payload = execution.model_dump(mode="json")

    def update_context(
        self, player_id: str, execution: AIExecution, manifest: dict[str, object]
    ) -> None:
        """Checkpoint the actual retrieved context before the one model request."""
        with self.database.sessions.begin() as session:
            row = session.get(AIExecutionRow, execution.id)
            if row is None or row.player_id != player_id:
                raise AppError(500, "ai_execution_missing", "Execução indisponível.")
            row.input_manifest = manifest
            row.payload = execution.model_dump(mode="json")

    def reserve(
        self,
        player_id: str,
        execution: AIExecution,
        settings: Settings,
        *,
        continuation: bool = False,
        session_hash: str | None = None,
        input_manifest: dict[str, object] | None = None,
        request_id: str | None = None,
    ) -> None:
        now = datetime.now(UTC).timestamp()
        with self.database.sessions.begin() as session:
            blocked = session.scalar(select(func.max(AIExecutionRow.blocked_until))) or 0
            if blocked > now:
                raise AppError(
                    429,
                    "ai_cooldown",
                    "Aguarde o intervalo informado pelo provedor.",
                    math.ceil(blocked - now),
                )
            count = (
                session.scalar(
                    select(func.count())
                    .select_from(AIExecutionRow)
                    .where(AIExecutionRow.created_at >= now - 86400)
                )
                or 0
            )
            if count >= settings.ai_max_calls_per_24h:
                raise AppError(
                    429,
                    "ai_budget_exhausted",
                    "O limite local de chamadas de IA nas últimas 24 horas foi atingido. "
                    "Consulte os relatórios e conversas salvos.",
                )
            last = session.scalar(select(func.max(AIExecutionRow.created_at)))
            if session_hash is not None:
                session_calls = (
                    session.scalar(
                        select(func.count())
                        .select_from(AIExecutionRow)
                        .where(
                            AIExecutionRow.session_hash == session_hash,
                            AIExecutionRow.created_at >= now - 86400,
                        )
                    )
                    or 0
                )
                if session_calls >= settings.ai_session_max_calls_per_24h:
                    raise AppError(
                        429,
                        "ai_session_budget",
                        "O limite de chamadas desta sessão nas últimas 24 horas foi atingido.",
                    )
            if (
                not continuation
                and last is not None
                and now - last < settings.ai_min_interval_seconds
            ):
                delay = math.ceil(settings.ai_min_interval_seconds - (now - last))
                raise AppError(
                    429,
                    "ai_cooldown",
                    "Aguarde o intervalo entre solicitações de IA.",
                    delay,
                )
            session.add(
                AIExecutionRow(
                    id=execution.id,
                    player_id=player_id,
                    created_at=now,
                    blocked_until=0,
                    session_hash=session_hash,
                    request_id=request_id or current_request_id(),
                    input_manifest=input_manifest,
                    payload=execution.model_dump(mode="json"),
                )
            )
        bind_execution(execution.id)
        emit_event("inference_reserved", execution_id=execution.id)

    def complete(
        self, player_id: str, execution: AIExecution, retry_after: int | None = None
    ) -> None:
        with self.database.sessions.begin() as session:
            row = session.get(AIExecutionRow, execution.id)
            if row is None or row.player_id != player_id:
                raise AppError(
                    500, "ai_execution_missing", "Não foi possível registrar a execução."
                )
            row.payload = execution.model_dump(mode="json")
            if retry_after:
                row.blocked_until = datetime.now(UTC).timestamp() + retry_after
        emit_event(
            "inference_finished",
            execution_id=execution.id,
            status=execution.status,
            error_code=execution.error_code,
            latency_ms=execution.latency_ms,
        )
