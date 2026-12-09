"""Keyset-paged, hash-verified final-lobby sources for private materialization jobs."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, func, insert, or_, select

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.infrastructure.database import Database
from app.modules.meta.models import (
    MetaCandidateRow,
    MetaLobbyRow,
    MetaSnapshotSourceRow,
)
from app.modules.meta.schemas import ReferenceSample
from app.modules.meta.scopes import reference_statement
from app.modules.players.observations import lobby_key
from app.modules.players.schemas import AnonymousLobby


@dataclass(frozen=True)
class SourceScope:
    set_number: int
    patch: str
    count: int


class ReferenceSources:
    def __init__(self, database: Database, batch_size: int = 100):
        if not 1 <= batch_size <= 1000:
            raise ValueError("Invalid source batch size")
        self.database, self.batch_size = database, batch_size

    def snapshot(
        self, set_number: int, patch: str | None
    ) -> tuple[ReferenceSample, str, dict[str, object]]:
        with self.database.sessions() as session:
            row = session.scalar(reference_statement(set_number, patch))
            if row is None:
                raise AppError(
                    404, "meta_reference_missing", "Não há referência salva neste recorte."
                )
            sample = ReferenceSample.model_validate(row.payload)
            raw_patch, lineage = row.patch, dict(row.lineage)
        self._link_legacy_snapshot(sample, lineage)
        return sample, raw_patch, lineage

    def _link_legacy_snapshot(self, sample: ReferenceSample, lineage: dict[str, object]) -> None:
        with self.database.sessions.begin() as session:
            count = session.scalar(
                select(func.count())
                .select_from(MetaSnapshotSourceRow)
                .where(MetaSnapshotSourceRow.snapshot_id == sample.snapshot_id)
            )
            if count == sample.game_count:
                return
            games = lineage.get("games")
            if (
                count
                or not isinstance(games, list)
                or len(games) != sample.game_count
                or len(games) > 1000
            ):
                raise AppError(
                    409, "meta_source_expired", "A origem desta referência está incompleta."
                )
            expected = {
                value["key"]: value["hash"]
                for value in games
                if isinstance(value, dict)
                and isinstance(value.get("key"), str)
                and isinstance(value.get("hash"), str)
            }
            if len(expected) != sample.game_count:
                raise AppError(
                    409, "meta_source_invalid", "A linhagem contém jogos ausentes ou repetidos."
                )
            keys = list(expected)
            linked = 0
            for start in range(0, len(keys), self.batch_size):
                rows = list(
                    session.scalars(
                        select(MetaLobbyRow).where(
                            MetaLobbyRow.key.in_(keys[start : start + self.batch_size])
                        )
                    )
                )
                for row in rows:
                    if (
                        row.snapshot_hash != expected[row.key]
                        or content_hash(row.payload) != row.snapshot_hash
                    ):
                        raise AppError(
                            409, "meta_source_changed", "Os lobbies não correspondem à referência."
                        )
                if rows:
                    session.execute(
                        insert(MetaSnapshotSourceRow),
                        [
                            {
                                "snapshot_id": sample.snapshot_id,
                                "source_key": row.key,
                                "source_hash": expected[row.key],
                                "played_at": row.played_at,
                            }
                            for row in rows
                        ],
                    )
                linked += len(rows)
            if linked != sample.game_count:
                raise AppError(
                    409, "meta_source_expired", "Parte dos lobbies de origem já não está salva."
                )

    def link_legacy_run(self, run_id: str, checkpoint: dict[str, Any]) -> None:
        if checkpoint.get("candidate_format") == "table-v1":
            return
        candidates = checkpoint.get("candidates", [])
        accepted = set(checkpoint.get("accepted", []))
        with self.database.sessions.begin() as session:
            existing = session.scalar(
                select(func.count())
                .select_from(MetaCandidateRow)
                .where(MetaCandidateRow.run_id == run_id)
            )
            if existing:
                return
            for start in range(0, len(candidates), self.batch_size):
                values = []
                for ordinal in range(start, min(start + self.batch_size, len(candidates))):
                    identifier = candidates[ordinal]
                    source = (
                        session.get(MetaLobbyRow, lobby_key("riot", identifier))
                        if identifier in accepted
                        else None
                    )
                    values.append(
                        {
                            "run_id": run_id,
                            "ordinal": ordinal,
                            "match_id": identifier,
                            "status": "accepted"
                            if identifier in accepted
                            else "skipped"
                            if ordinal < checkpoint["cursor"]
                            else "pending",
                            "source_key": source.key if source else None,
                            "source_hash": source.snapshot_hash if source else None,
                        }
                    )
                if values:
                    session.execute(insert(MetaCandidateRow), values)

    def run_scopes(self, run_id: str) -> list[SourceScope]:
        with self.database.sessions() as session:
            values = session.execute(
                select(MetaLobbyRow.set_number, MetaLobbyRow.patch, func.count())
                .join(MetaCandidateRow, MetaCandidateRow.source_key == MetaLobbyRow.key)
                .where(MetaCandidateRow.run_id == run_id, MetaCandidateRow.status == "accepted")
                .group_by(MetaLobbyRow.set_number, MetaLobbyRow.patch)
            ).all()
            return [SourceScope(number, patch, count) for number, patch, count in values]

    def games(
        self, *, snapshot_id: str | None = None, run_id: str | None = None, scope: SourceScope
    ) -> Iterator[tuple[str, str, AnonymousLobby]]:
        if (snapshot_id is None) == (run_id is None):
            raise ValueError("Choose exactly one source manifest")
        last: tuple[float, str] | None = None
        total = 0
        while True:
            with self.database.sessions() as session:
                statement: Select[Any, Any, float, dict[str, object]]
                if snapshot_id is not None:
                    statement = (
                        select(
                            MetaSnapshotSourceRow.source_key,
                            MetaSnapshotSourceRow.source_hash,
                            MetaSnapshotSourceRow.played_at,
                            MetaLobbyRow.payload,
                        )
                        .outerjoin(
                            MetaLobbyRow, MetaLobbyRow.key == MetaSnapshotSourceRow.source_key
                        )
                        .where(MetaSnapshotSourceRow.snapshot_id == snapshot_id)
                    )
                    key, time = MetaSnapshotSourceRow.source_key, MetaSnapshotSourceRow.played_at
                else:
                    statement = (
                        select(
                            MetaCandidateRow.source_key,
                            MetaCandidateRow.source_hash,
                            MetaLobbyRow.played_at,
                            MetaLobbyRow.payload,
                        )
                        .outerjoin(MetaLobbyRow, MetaLobbyRow.key == MetaCandidateRow.source_key)
                        .where(
                            MetaCandidateRow.run_id == run_id,
                            MetaCandidateRow.status == "accepted",
                            MetaLobbyRow.set_number == scope.set_number,
                            MetaLobbyRow.patch == scope.patch,
                        )
                    )
                    key, time = MetaLobbyRow.key, MetaLobbyRow.played_at
                if last is not None:
                    statement = statement.where(
                        or_(time < last[0], (time == last[0]) & (key > last[1]))
                    )
                rows = session.execute(
                    statement.order_by(time.desc(), key).limit(self.batch_size)
                ).all()
            if not rows:
                break
            for source_key, digest, played_at, payload in rows:
                if not isinstance(source_key, str) or not isinstance(digest, str):
                    raise AppError(409, "meta_source_invalid", "A origem do lobby está incompleta.")
                if payload is None:
                    raise AppError(
                        409, "meta_source_expired", "Um lobby de origem já não está salvo."
                    )
                if content_hash(payload) != digest:
                    raise AppError(409, "meta_source_changed", "O conteúdo de origem foi alterado.")
                lobby = AnonymousLobby.model_validate(payload)
                if (
                    lobby.set_number != scope.set_number
                    or lobby.patch != scope.patch
                    or lobby.queue_id != 1100
                    or lobby.played_at.timestamp() != played_at
                ):
                    raise AppError(409, "meta_source_changed", "O recorte de origem foi alterado.")
                total += 1
                yield source_key, digest, lobby
                last = played_at, source_key
        if total != scope.count:
            raise AppError(
                409, "meta_source_expired", "A referência não contém todos os lobbies previstos."
            )
