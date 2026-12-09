"""Explicit durable work requests. Interrupted jobs pause; they never replay automatically."""

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import Field
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.core.errors import AppError
from app.core.schemas import StrictModel
from app.infrastructure.database import Database
from app.modules.meta.models import MetaJobRow, MetaRunRow
from app.modules.meta.schemas import CollectionState


class MetaJob(StrictModel):
    id: str
    kind: Literal["collection", "rebuild"]
    status: Literal["queued", "running", "paused", "complete", "failed"]
    run_id: str | None
    created_at: datetime
    updated_at: datetime
    cancel_requested: bool
    result: dict[str, object] | None
    error_code: str | None


class RebuildJobRequest(StrictModel):
    set_number: int = Field(ge=1, le=100, strict=True)
    patch: str | None = Field(default=None, pattern=r"^\d+\.\d+$", max_length=12)


class MetaJobs:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def view(row: MetaJobRow) -> MetaJob:
        return MetaJob.model_validate(
            {
                "id": row.id,
                "kind": row.kind,
                "status": row.status,
                "run_id": row.run_id,
                "created_at": datetime.fromtimestamp(row.created_at, UTC),
                "updated_at": datetime.fromtimestamp(row.updated_at, UTC),
                "cancel_requested": row.cancel_requested,
                "result": row.result,
                "error_code": row.error_code,
            }
        )

    def enqueue(
        self,
        kind: Literal["collection", "rebuild"],
        request: dict[str, object],
        state: CollectionState | None = None,
        checkpoint: dict[str, object] | None = None,
    ) -> MetaJob:
        now = datetime.now(UTC).timestamp()
        try:
            with self.database.sessions.begin() as session:
                if state is not None:
                    current = session.get(MetaRunRow, state.id)
                    if current is not None:
                        state.requests_reserved = max(
                            state.requests_reserved,
                            CollectionState.model_validate(current.payload).requests_reserved,
                        )
                    session.merge(
                        MetaRunRow(
                            id=state.id,
                            updated_at=now,
                            payload=state.model_dump(mode="json"),
                            checkpoint=checkpoint or {},
                        )
                    )
                row = MetaJobRow(
                    id=str(uuid4()),
                    kind=kind,
                    status="queued",
                    active_slot="meta",
                    run_id=state.id if state else None,
                    created_at=now,
                    updated_at=now,
                    claimed_by=None,
                    cancel_requested=False,
                    request=request,
                    result=None,
                    error_code=None,
                )
                session.add(row)
                session.flush()
                result = self.view(row)
                old = list(
                    session.scalars(
                        select(MetaJobRow.id)
                        .where(MetaJobRow.active_slot.is_(None))
                        .order_by(MetaJobRow.created_at.desc())
                        .offset(200)
                    )
                )
                if old:
                    session.execute(delete(MetaJobRow).where(MetaJobRow.id.in_(old)))
                return result
        except IntegrityError:
            raise AppError(
                409,
                "meta_collection_busy",
                "Já existe um trabalho de referência em fila ou execução.",
            ) from None

    def get(self, job_id: str) -> MetaJob:
        with self.database.sessions() as session:
            row = session.get(MetaJobRow, job_id)
            if row is None:
                raise AppError(404, "meta_job_not_found", "Trabalho não encontrado.")
            return self.view(row)

    def recent(self) -> list[MetaJob]:
        with self.database.sessions() as session:
            return [
                self.view(row)
                for row in session.scalars(
                    select(MetaJobRow).order_by(MetaJobRow.created_at.desc()).limit(20)
                )
            ]

    def claim(self, owner: str) -> tuple[MetaJob, dict[str, object]] | None:
        with self.database.sessions.begin() as session:
            query = (
                select(MetaJobRow)
                .where(MetaJobRow.status == "queued")
                .order_by(MetaJobRow.created_at)
                .limit(1)
            )
            if self.database.engine.dialect.name == "postgresql":
                query = query.with_for_update(skip_locked=True)
            row = session.scalar(query)
            if row is None:
                return None
            claimed = session.scalar(
                update(MetaJobRow)
                .where(MetaJobRow.id == row.id, MetaJobRow.status == "queued")
                .values(
                    status="running", claimed_by=owner, updated_at=datetime.now(UTC).timestamp()
                )
                .returning(MetaJobRow.id)
            )
            if claimed is None:
                return None
            session.refresh(row)
            return self.view(row), dict(row.request)

    def heartbeat(self, job_id: str, owner: str) -> bool:
        with self.database.sessions.begin() as session:
            row = session.get(MetaJobRow, job_id)
            if row is None or row.claimed_by != owner or row.status != "running":
                raise AppError(409, "meta_job_ownership_lost", "A posse do trabalho mudou.")
            row.updated_at = datetime.now(UTC).timestamp()
            return row.cancel_requested

    def fence(self, job_id: str, owner: str) -> None:
        with self.database.sessions() as session:
            row = session.get(MetaJobRow, job_id)
            if row is None or row.claimed_by != owner or row.status != "running":
                raise AppError(409, "meta_job_ownership_lost", "A posse do trabalho mudou.")
            if row.cancel_requested:
                raise AppError(409, "meta_job_cancelled", "O trabalho foi pausado pelo operador.")

    def cancel(self, job_id: str) -> MetaJob:
        with self.database.sessions.begin() as session:
            row = session.get(MetaJobRow, job_id)
            if row is None:
                raise AppError(404, "meta_job_not_found", "Trabalho não encontrado.")
            if row.status in {"queued", "running"}:
                row.cancel_requested = True
                if row.status == "queued":
                    row.status, row.active_slot = "paused", None
                    if row.run_id:
                        run = session.get(MetaRunRow, row.run_id)
                        if run:
                            state = CollectionState.model_validate(run.payload)
                            state.status = "paused"
                            run.payload = state.model_dump(mode="json")
                row.updated_at = datetime.now(UTC).timestamp()
            return self.view(row)

    def cancel_run(self, run_id: str) -> MetaJob | None:
        with self.database.sessions() as session:
            identifier = session.scalar(
                select(MetaJobRow.id).where(
                    MetaJobRow.run_id == run_id, MetaJobRow.active_slot == "meta"
                )
            )
        return self.cancel(identifier) if identifier else None

    def finish(
        self,
        job_id: str,
        owner: str,
        status: Literal["complete", "paused", "failed"],
        result: dict[str, object] | None = None,
        error_code: str | None = None,
    ) -> None:
        with self.database.sessions.begin() as session:
            claimed = session.scalar(
                update(MetaJobRow)
                .where(
                    MetaJobRow.id == job_id,
                    MetaJobRow.claimed_by == owner,
                    MetaJobRow.status == "running",
                )
                .values(
                    status=status,
                    active_slot=None,
                    result=result,
                    error_code=error_code,
                    updated_at=datetime.now(UTC).timestamp(),
                )
                .returning(MetaJobRow.id)
            )
            if claimed is None:
                raise AppError(409, "meta_job_ownership_lost", "A posse do trabalho mudou.")

    def recover_interrupted(self) -> None:
        # Only the exclusive worker invokes this. Queued explicit requests are untouched.
        with self.database.sessions.begin() as session:
            for job in session.scalars(select(MetaJobRow).where(MetaJobRow.status == "running")):
                job.updated_at = datetime.now(UTC).timestamp()
                job.status, job.active_slot, job.error_code = (
                    "paused",
                    None,
                    "meta_worker_interrupted",
                )
                if job.run_id:
                    row = session.get(MetaRunRow, job.run_id)
                    if row:
                        state = CollectionState.model_validate(row.payload)
                        state.status, state.error_code = "paused", "meta_worker_interrupted"
                        row.payload = state.model_dump(mode="json")
