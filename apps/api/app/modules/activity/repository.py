from datetime import UTC, datetime
from typing import cast

from sqlalchemy import func, select

from app.core.config import Settings
from app.infrastructure.database import Database
from app.modules.activity.models import EvaluationRunRow
from app.modules.activity.schemas import (
    BudgetUsage,
    EvaluationRun,
    ExecutionEntry,
    LabState,
    TurnTrace,
)
from app.modules.coach.models import CoachTurnRow
from app.modules.coach.schemas import CoachTurn
from app.modules.generation.models import AIExecutionRow
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.knowledge.models import EmbeddingExecutionRow
from app.modules.knowledge.schemas import EmbeddingExecution


def budget(times: list[float], limit: int, blocked: float = 0) -> BudgetUsage:
    now = datetime.now(UTC).timestamp()
    ordered = sorted(value for value in times if value >= now - 86400)
    release = ordered[len(ordered) - limit] + 86400 if len(ordered) >= limit else 0
    next_time = max(release, blocked)
    return BudgetUsage(
        limit=limit,
        reserved=len(ordered),
        remaining=max(0, limit - len(ordered)),
        next_available_at=datetime.fromtimestamp(next_time, UTC) if next_time > now else None,
    )


class LabRepository:
    def __init__(self, database: Database):
        self.database = database

    def save_evaluation(self, run: EvaluationRun) -> None:
        with self.database.sessions.begin() as session:
            session.add(
                EvaluationRunRow(
                    id=run.id,
                    created_at=run.created_at.timestamp(),
                    payload=run.model_dump(mode="json"),
                )
            )

    def state(
        self,
        settings: Settings,
        session_hash: str,
        limit: int,
        offset: int,
        kind: str | None,
        status: str | None,
    ) -> LabState:
        now = datetime.now(UTC).timestamp()
        with self.database.sessions() as session:
            generation_times = list(
                session.scalars(
                    select(AIExecutionRow.created_at).where(
                        AIExecutionRow.created_at >= now - 86400
                    )
                )
            )
            session_times = list(
                session.scalars(
                    select(AIExecutionRow.created_at).where(
                        AIExecutionRow.created_at >= now - 86400,
                        AIExecutionRow.session_hash == session_hash,
                    )
                )
            )
            embedding_times = list(
                session.scalars(
                    select(EmbeddingExecutionRow.created_at).where(
                        EmbeddingExecutionRow.created_at >= now - 86400
                    )
                )
            )
            blocked = session.scalar(select(func.max(AIExecutionRow.blocked_until))) or 0
            last = max(generation_times, default=0)
            blocked = max(blocked, last + settings.ai_min_interval_seconds)
            embed_blocked = (
                session.scalar(select(func.max(EmbeddingExecutionRow.blocked_until))) or 0
            )
            entries = []
            total = 0
            tables: list[tuple[type[AIExecutionRow] | type[EmbeddingExecutionRow], str]] = [
                (AIExecutionRow, "generation"),
                (EmbeddingExecutionRow, "embedding"),
            ]
            for table, entry_kind in tables:
                if kind is not None and kind != entry_kind:
                    continue
                statement = select(table)
                count_statement = select(func.count()).select_from(table)
                if status:
                    statement = statement.where(table.payload["status"].as_string() == status)
                    count_statement = count_statement.where(
                        table.payload["status"].as_string() == status
                    )
                total += session.scalar(count_statement) or 0
                for raw_row in session.scalars(
                    statement.order_by(table.created_at.desc()).limit(offset + limit)
                ):
                    row = cast(AIExecutionRow | EmbeddingExecutionRow, raw_row)
                    if entry_kind == "generation":
                        execution = AIExecution.model_validate(row.payload)
                        entries.append(
                            ExecutionEntry(
                                id=execution.id,
                                kind="generation",
                                purpose=execution.prompt_id,
                                model=execution.requested_model,
                                actual_model=execution.actual_model,
                                prompt_version=execution.prompt_version,
                                status=execution.status,
                                error_code=execution.error_code,
                                created_at=execution.created_at,
                                latency_ms=execution.latency_ms,
                                usage=execution.usage,
                                context_chars=execution.context_chars,
                            )
                        )
                    else:
                        embedded = EmbeddingExecution.model_validate(row.payload)
                        entries.append(
                            ExecutionEntry(
                                id=embedded.id,
                                kind="embedding",
                                purpose=embedded.purpose,
                                model=embedded.model,
                                status=embedded.status,
                                error_code=embedded.error_code,
                                created_at=embedded.created_at,
                                latency_ms=embedded.latency_ms,
                                usage=TokenUsage(input_tokens=embedded.input_tokens),
                                dimensions=embedded.dimensions,
                            )
                        )
            entries.sort(key=lambda entry: (entry.created_at, entry.id), reverse=True)
            traces = []
            for turn_row in session.scalars(
                select(CoachTurnRow).order_by(CoachTurnRow.created_at.desc()).limit(20)
            ):
                turn = CoachTurn.model_validate(turn_row.payload)
                retrieved = 0
                for tool in turn.tool_executions:
                    data = tool.result.get("data")
                    if tool.name == "search_knowledge" and isinstance(data, dict):
                        hits = data.get("hits", [])
                        retrieved += len(hits) if isinstance(hits, list) else 0
                traces.append(
                    TurnTrace(
                        id=turn.id,
                        created_at=turn.created_at,
                        status=turn.status,
                        model_calls=len(turn.executions),
                        tools=[tool.name for tool in turn.tool_executions],
                        failed_tools=sum(tool.status == "error" for tool in turn.tool_executions),
                        retrieved_chunks=retrieved,
                        cited_sources=len(turn.citations),
                        error_code=turn.error_code,
                    )
                )
            evaluation_row = session.scalar(
                select(EvaluationRunRow).order_by(EvaluationRunRow.created_at.desc()).limit(1)
            )
            return LabState(
                generation_budget=budget(generation_times, settings.ai_max_calls_per_24h, blocked),
                session_budget=budget(
                    session_times, settings.ai_session_max_calls_per_24h, blocked
                ),
                embedding_budget=budget(
                    embedding_times, settings.embedding_max_calls_per_24h, embed_blocked
                ),
                executions=entries[offset : offset + limit],
                total_executions=total,
                turns=traces,
                evaluation=EvaluationRun.model_validate(evaluation_row.payload)
                if evaluation_row
                else None,
            )
