from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, insert, select

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.infrastructure.database import Database
from app.modules.meta.models import (
    MetaCandidateRow,
    MetaGroupRow,
    MetaLobbyRow,
    MetaRunRow,
    MetaSnapshotRow,
    MetaSnapshotSourceRow,
)
from app.modules.meta.schemas import (
    CollectionState,
    ReferenceSample,
)
from app.modules.meta.scopes import reference_statement
from app.modules.players.observations import lobby_key
from app.modules.players.schemas import AnonymousLobby


class MetaRepository:
    def __init__(self, database: Database):
        self.database = database
        self.source_capacity = 2000

    def latest_run(self) -> CollectionState | None:
        with self.database.sessions() as session:
            row = session.scalar(select(MetaRunRow).order_by(MetaRunRow.updated_at.desc()).limit(1))
            return CollectionState.model_validate(row.payload) if row else None

    def load_run(self, run_id: str) -> tuple[CollectionState, dict[str, Any]]:
        with self.database.sessions() as session:
            row = session.get(MetaRunRow, run_id)
            if row is None:
                raise AppError(404, "meta_run_not_found", "Coleta não encontrada.")
            return CollectionState.model_validate(row.payload), dict(row.checkpoint)

    def save_run(self, state: CollectionState, checkpoint: dict[str, Any]) -> None:
        state.updated_at = datetime.now(UTC)
        with self.database.sessions.begin() as session:
            existing = session.get(MetaRunRow, state.id)
            if existing is not None:
                state.requests_reserved = max(
                    state.requests_reserved,
                    CollectionState.model_validate(existing.payload).requests_reserved,
                )
            session.merge(
                MetaRunRow(
                    id=state.id,
                    updated_at=state.updated_at.timestamp(),
                    payload=state.model_dump(mode="json"),
                    checkpoint=checkpoint,
                )
            )
            # Retain at most twenty operational checkpoints; never trim an active run.
            old = list(
                session.scalars(
                    select(MetaRunRow).order_by(MetaRunRow.updated_at.desc()).offset(20)
                )
            )
            for row in old:
                if row.payload.get("status") not in {"running", "queued"}:
                    session.delete(row)

    def save_candidates(
        self, state: CollectionState, checkpoint: dict[str, Any], candidates: list[str]
    ) -> None:
        with self.database.sessions.begin() as session:
            run = session.get(MetaRunRow, state.id)
            if run is None:
                raise AppError(404, "meta_run_not_found", "Coleta não encontrada.")
            session.execute(delete(MetaCandidateRow).where(MetaCandidateRow.run_id == state.id))
            for start in range(0, len(candidates), 500):
                session.execute(
                    insert(MetaCandidateRow),
                    [
                        {
                            "run_id": state.id,
                            "ordinal": index,
                            "match_id": candidates[index],
                            "status": "pending",
                        }
                        for index in range(start, min(start + 500, len(candidates)))
                    ],
                )
            checkpoint.update(
                candidate_format="table-v1",
                candidate_count=len(candidates),
                candidates=[],
                accepted=[],
                cursor=0,
            )
            run.checkpoint = dict(checkpoint)
            state.requests_reserved = CollectionState.model_validate(run.payload).requests_reserved
            run.payload = state.model_dump(mode="json")
            run.updated_at = state.updated_at.timestamp()

    def next_candidate(self, run_id: str, checkpoint: dict[str, Any]) -> str:
        if checkpoint.get("candidate_format") != "table-v1":
            return str(checkpoint["candidates"][checkpoint["cursor"]])
        with self.database.sessions() as session:
            row = session.get(MetaCandidateRow, (run_id, checkpoint["cursor"]))
            if row is None:
                raise AppError(409, "meta_candidate_missing", "A lista de coleta está incompleta.")
            return row.match_id

    def reserve_request(self, run_id: str) -> None:
        with self.database.sessions.begin() as session:
            row = session.get(MetaRunRow, run_id)
            if row is None:
                raise AppError(404, "meta_run_not_found", "Coleta não encontrada.")
            state = CollectionState.model_validate(row.payload)
            if state.status != "running" or state.requests_reserved >= state.request.max_requests:
                raise AppError(
                    429, "meta_request_budget", "A coleta atingiu seu limite de consultas."
                )
            state.requests_reserved += 1
            state.updated_at = datetime.now(UTC)
            row.payload = state.model_dump(mode="json")
            row.updated_at = state.updated_at.timestamp()

    def recover(self) -> None:
        with self.database.sessions.begin() as session:
            for row in session.scalars(select(MetaRunRow)):
                state = CollectionState.model_validate(row.payload)
                if state.status == "running":
                    state.status = "paused"
                    state.error_code = "meta_interrupted"
                    row.payload = state.model_dump(mode="json")

    def lobby(self, match_id: str) -> AnonymousLobby | None:
        with self.database.sessions() as session:
            row = session.get(MetaLobbyRow, lobby_key("riot", match_id))
            return AnonymousLobby.model_validate(row.payload) if row else None

    def checkpoint_game(
        self,
        state: CollectionState,
        checkpoint: dict[str, Any],
        match_id: str,
        lobby: AnonymousLobby | None,
    ) -> None:
        """Commit sanitized acquisition and cursor together; never advance after a partial save."""
        now = datetime.now(UTC)
        with self.database.sessions.begin() as session:
            run = session.get(MetaRunRow, state.id)
            if run is None:
                raise AppError(404, "meta_run_not_found", "Coleta não encontrada.")
            # Request reservations were committed independently before each actual HTTP attempt.
            state.requests_reserved = CollectionState.model_validate(run.payload).requests_reserved
            if lobby is not None:
                payload = lobby.model_dump(mode="json")
                key = lobby_key("riot", match_id)
                if session.get(MetaLobbyRow, key) is None:
                    count = session.scalar(select(func.count()).select_from(MetaLobbyRow)) or 0
                    if count >= self.source_capacity:
                        raise AppError(
                            409,
                            "meta_source_capacity",
                            "A capacidade local de lobbies foi atingida. "
                            "Revise retenção/capacidade antes de ampliar a coleta.",
                        )
                    session.add(
                        MetaLobbyRow(
                            key=key,
                            acquired_at=now.timestamp(),
                            played_at=lobby.played_at.timestamp(),
                            set_number=lobby.set_number,
                            patch=lobby.patch,
                            snapshot_hash=content_hash(payload),
                            payload=payload,
                        )
                    )
                if checkpoint.get("candidate_format") == "table-v1":
                    candidate = session.get(MetaCandidateRow, (state.id, checkpoint["cursor"] - 1))
                    if candidate is None or candidate.match_id != match_id:
                        raise AppError(
                            409, "meta_candidate_missing", "A lista de coleta foi alterada."
                        )
                    stored = session.get(MetaLobbyRow, key)
                    candidate.source_key = key
                    candidate.source_hash = (
                        stored.snapshot_hash if stored else content_hash(payload)
                    )
                    candidate.status = "accepted"
            elif checkpoint.get("candidate_format") == "table-v1":
                candidate = session.get(MetaCandidateRow, (state.id, checkpoint["cursor"] - 1))
                if candidate is not None:
                    candidate.status = "skipped"
            state.updated_at = now
            run.updated_at = now.timestamp()
            run.payload = state.model_dump(mode="json")
            run.checkpoint = checkpoint

    def games(self, ids: list[str]) -> list[tuple[str, str, AnonymousLobby]]:
        if len(ids) > 1000:
            raise ValueError("Reference sample exceeds 1000 games")
        result = []
        # Small batches also work on older SQLite builds with limited bound parameters.
        with self.database.sessions() as session:
            for start in range(0, len(ids), 200):
                keys = [lobby_key("riot", item) for item in ids[start : start + 200]]
                for row in session.scalars(select(MetaLobbyRow).where(MetaLobbyRow.key.in_(keys))):
                    result.append(
                        (row.key, row.snapshot_hash, AnonymousLobby.model_validate(row.payload))
                    )
        return result

    def rebuild_inputs(
        self, set_number: int, patch: str | None
    ) -> tuple[ReferenceSample, str, list[tuple[str, str, AnonymousLobby]], dict[str, object]]:
        with self.database.sessions() as session:
            snapshot = session.scalar(reference_statement(set_number, patch))
            if snapshot is None:
                raise AppError(
                    404, "meta_reference_missing", "Não há referência salva neste recorte."
                )
            sample = ReferenceSample.model_validate(snapshot.payload)
            source = snapshot.lineage.get("games")
            if (
                not isinstance(source, list)
                or len(source) != sample.game_count
                or not 1 <= len(source) <= 1000
            ):
                raise AppError(
                    409, "meta_source_invalid", "A linhagem desta referência está incompleta."
                )
            expected: dict[str, str] = {}
            for value in source:
                if (
                    not isinstance(value, dict)
                    or not isinstance(value.get("key"), str)
                    or not isinstance(value.get("hash"), str)
                ):
                    raise AppError(
                        409, "meta_source_invalid", "A linhagem desta referência está incompleta."
                    )
                expected[value["key"]] = value["hash"]
            if len(expected) != sample.game_count:
                raise AppError(409, "meta_source_invalid", "A linhagem contém jogos repetidos.")
            games = []
            keys = list(expected)
            for start in range(0, len(keys), 200):
                for row in session.scalars(
                    select(MetaLobbyRow).where(MetaLobbyRow.key.in_(keys[start : start + 200]))
                ):
                    if (
                        row.snapshot_hash != expected[row.key]
                        or content_hash(row.payload) != row.snapshot_hash
                        or row.set_number != snapshot.set_number
                        or row.patch != snapshot.patch
                    ):
                        raise AppError(
                            409,
                            "meta_source_changed",
                            "Os dados de origem não correspondem à referência.",
                        )
                    lobby = AnonymousLobby.model_validate(row.payload)
                    if (
                        lobby.queue_id != 1100
                        or lobby.set_number != snapshot.set_number
                        or lobby.patch != snapshot.patch
                    ):
                        raise AppError(
                            409, "meta_source_changed", "O recorte de origem foi alterado."
                        )
                    games.append((row.key, row.snapshot_hash, lobby))
            if len(games) != sample.game_count:
                raise AppError(
                    409, "meta_source_expired", "Parte dos lobbies de origem já não está salva."
                )
            return sample, snapshot.patch, games, dict(snapshot.lineage)

    def published(self, snapshot_id: str) -> tuple[ReferenceSample, int]:
        with self.database.sessions() as session:
            row = session.get(MetaSnapshotRow, snapshot_id)
            if row is None:
                raise AppError(404, "meta_reference_missing", "Referência não encontrada.")
            count = session.scalar(
                select(func.count())
                .select_from(MetaGroupRow)
                .where(MetaGroupRow.snapshot_id == snapshot_id)
            )
            return ReferenceSample.model_validate(row.payload), int(count or 0)

    def publish(
        self,
        sample: ReferenceSample,
        patch: str,
        groups: list[dict[str, Any]],
        lineage: dict[str, object],
    ) -> None:
        with self.database.sessions.begin() as session:
            if session.get(MetaSnapshotRow, sample.snapshot_id) is not None:
                return
            session.add(
                MetaSnapshotRow(
                    id=sample.snapshot_id,
                    set_number=sample.set_number,
                    patch=patch,
                    computed_at=sample.computed_at.timestamp(),
                    payload=sample.model_dump(mode="json"),
                    lineage=lineage,
                )
            )
            session.flush()
            for start in range(0, len(groups), 500):
                session.execute(
                    insert(MetaGroupRow),
                    [
                        {
                            **group,
                            "composition_key": group["details"].get("composition_key"),
                            "trait_id": group["details"].get("trait"),
                            "unit_present": group["details"].get("unit_present"),
                        }
                        for group in groups[start : start + 500]
                    ],
                )
            # Publication and trimming are one transaction; the prior snapshot survives failures.
            old = list(
                session.scalars(
                    select(MetaSnapshotRow).order_by(MetaSnapshotRow.computed_at.desc()).offset(8)
                )
            )
            for row in old:
                session.execute(delete(MetaGroupRow).where(MetaGroupRow.snapshot_id == row.id))
                session.delete(row)

    def prune(self) -> None:
        # Paused legacy runs also pin accepted data before capacity/age cleanup.
        from app.modules.meta.sources import ReferenceSources

        with self.database.sessions() as session:
            legacy_runs = [
                (run.id, dict(run.checkpoint))
                for run in session.scalars(
                    select(MetaRunRow).where(
                        MetaRunRow.payload["status"]
                        .as_string()
                        .in_(["running", "queued", "paused"]),
                        MetaRunRow.checkpoint["end_time"].as_float()
                        >= (datetime.now(UTC) - timedelta(days=14)).timestamp(),
                    )
                )
                if run.checkpoint.get("candidate_format") != "table-v1"
            ]
        for identifier, checkpoint in legacy_runs:
            ReferenceSources(self.database).link_legacy_run(identifier, checkpoint)
        with self.database.sessions.begin() as session:
            # Legacy manifests are bounded (<=1000 games). Link their retained sources
            # before pruning, without changing any original payload or fingerprint.
            for snapshot in session.scalars(
                select(MetaSnapshotRow).where(MetaSnapshotRow.state == "published")
            ):
                games = snapshot.lineage.get("games", [])
                if isinstance(games, list) and len(games) <= 1000:
                    for item in games:
                        if (
                            not isinstance(item, dict)
                            or not isinstance(item.get("key"), str)
                            or not isinstance(item.get("hash"), str)
                        ):
                            continue
                        if session.get(MetaSnapshotSourceRow, (snapshot.id, item["key"])) is None:
                            source = session.get(MetaLobbyRow, item["key"])
                            if source is not None:
                                session.add(
                                    MetaSnapshotSourceRow(
                                        snapshot_id=snapshot.id,
                                        source_key=source.key,
                                        source_hash=item["hash"],
                                        played_at=source.played_at,
                                    )
                                )
            expired = list(
                session.scalars(
                    select(MetaSnapshotRow).where(
                        MetaSnapshotRow.state == "published",
                        MetaSnapshotRow.computed_at
                        < (datetime.now(UTC) - timedelta(days=30)).timestamp(),
                    )
                )
            )
            for snapshot in expired:
                session.delete(snapshot)
            session.flush()
            pinned = (
                select(MetaSnapshotSourceRow.source_key)
                .join(MetaSnapshotRow)
                .where(MetaSnapshotRow.state.in_(["published", "staging"]))
            )
            active_runs = select(MetaRunRow.id).where(
                MetaRunRow.payload["status"].as_string().in_(["running", "queued", "paused"]),
                MetaRunRow.checkpoint["end_time"].as_float()
                >= (datetime.now(UTC) - timedelta(days=14)).timestamp(),
            )
            active = select(MetaCandidateRow.source_key).where(
                MetaCandidateRow.run_id.in_(active_runs), MetaCandidateRow.source_key.is_not(None)
            )
            session.execute(
                delete(MetaLobbyRow).where(
                    MetaLobbyRow.acquired_at < (datetime.now(UTC) - timedelta(days=30)).timestamp(),
                    MetaLobbyRow.key.not_in(pinned),
                    MetaLobbyRow.key.not_in(active),
                )
            )
            overflow = list(
                session.scalars(
                    select(MetaLobbyRow.key)
                    .order_by(MetaLobbyRow.played_at.desc(), MetaLobbyRow.key)
                    .offset(self.source_capacity)
                )
            )
            for start in range(0, len(overflow), 200):
                session.execute(
                    delete(MetaLobbyRow).where(
                        MetaLobbyRow.key.in_(overflow[start : start + 200]),
                        MetaLobbyRow.key.not_in(pinned),
                        MetaLobbyRow.key.not_in(active),
                    )
                )
