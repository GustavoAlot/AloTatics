"""Chunked private staging and one small atomic publication switch."""

from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime
from itertools import islice
from typing import Any

from sqlalchemy import delete, func, insert, select

from app.core.errors import AppError
from app.infrastructure.database import Database
from app.modules.meta.models import MetaGroupRow, MetaSnapshotRow, MetaSnapshotSourceRow
from app.modules.meta.schemas import ReferenceSample
from app.modules.meta.streaming import PreparedReference


def batches(values: Iterable[dict[str, Any]], size: int = 500) -> Iterator[list[dict[str, Any]]]:
    iterator = iter(values)
    while chunk := list(islice(iterator, size)):
        yield chunk


class ReferencePublisher:
    def __init__(self, database: Database):
        self.database = database

    def publish(
        self,
        prepared: PreparedReference,
        raw_patch: str,
        lineage: dict[str, object] | None = None,
        fence: Callable[[], None] | None = None,
    ) -> tuple[ReferenceSample, int]:
        sample = prepared.sample
        self.discard_expired_staging()
        if fence:
            fence()
        with self.database.sessions.begin() as session:
            existing = session.get(MetaSnapshotRow, sample.snapshot_id)
            if existing is not None and existing.state == "published":
                count = session.scalar(
                    select(func.count())
                    .select_from(MetaGroupRow)
                    .where(MetaGroupRow.snapshot_id == existing.id)
                )
                return ReferenceSample.model_validate(existing.payload), int(count or 0)
            if existing is not None:
                session.execute(
                    delete(MetaGroupRow).where(MetaGroupRow.snapshot_id == sample.snapshot_id)
                )
                session.execute(
                    delete(MetaSnapshotSourceRow).where(
                        MetaSnapshotSourceRow.snapshot_id == sample.snapshot_id
                    )
                )
            session.merge(
                MetaSnapshotRow(
                    id=sample.snapshot_id,
                    state="staging",
                    set_number=sample.set_number,
                    patch=raw_patch,
                    computed_at=sample.computed_at.timestamp(),
                    payload=sample.model_dump(mode="json"),
                    lineage={**prepared.lineage, **(lineage or {})},
                )
            )
        try:
            source_count = count = 0
            for chunk in batches(prepared.sources()):
                if fence:
                    fence()
                with self.database.sessions.begin() as session:
                    session.execute(insert(MetaSnapshotSourceRow), chunk)
                source_count += len(chunk)
            for chunk in batches(prepared.rows()):
                if fence:
                    fence()
                with self.database.sessions.begin() as session:
                    session.execute(insert(MetaGroupRow), chunk)
                count += len(chunk)
            if source_count != sample.game_count or not count:
                raise AppError(409, "meta_publication_incomplete", "A referência ficou incompleta.")
            if fence:
                fence()
            with self.database.sessions.begin() as session:
                row = session.get(MetaSnapshotRow, sample.snapshot_id)
                if row is None or row.state != "staging":
                    raise AppError(
                        409, "meta_publication_changed", "A publicação foi interrompida."
                    )
                row.state = "published"
                old = list(
                    session.scalars(
                        select(MetaSnapshotRow)
                        .where(MetaSnapshotRow.state == "published")
                        .order_by(MetaSnapshotRow.computed_at.desc())
                        .offset(8)
                    )
                )
                for previous in old:
                    session.delete(previous)
            return sample, count
        except BaseException:
            with self.database.sessions.begin() as session:
                row = session.get(MetaSnapshotRow, sample.snapshot_id)
                if row is not None and row.state == "staging":
                    row.state = "failed"
            raise

    def discard_expired_staging(self) -> None:
        # Only disposable, unpublished output is eligible; never source/user history.
        cutoff = datetime.now(UTC).timestamp() - 86400
        with self.database.sessions.begin() as session:
            for row in session.scalars(
                select(MetaSnapshotRow).where(
                    MetaSnapshotRow.state == "failed", MetaSnapshotRow.computed_at < cutoff
                )
            ):
                session.delete(row)
