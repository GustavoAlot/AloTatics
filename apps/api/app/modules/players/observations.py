"""Only sanitized lobby DTOs cross this persistence boundary; no opponent identity."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.provenance import content_hash
from app.infrastructure.database import Database
from app.modules.players.models import CollectedLobbyRow, RankObservationRow
from app.modules.players.schemas import AnonymousLobby, MatchAcquisition, RankObservation, Source

LOBBY_RETENTION_DAYS = 30
MAX_COLLECTED_LOBBIES = 1000
MAX_RANK_OBSERVATIONS = 200
LOBBY_NORMALIZATION_VERSION = "anonymous-final-board-v1"


def lobby_key(source: Source, match_id: str) -> str:
    # Private match deduplication, not a participant pseudonym or cross-game identity.
    return content_hash({"source": source, "match_id": match_id})


class ObservationRepository:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def record(
        session: Session,
        player_id: str,
        source: Source,
        acquisitions: list[MatchAcquisition],
        rank: RankObservation | None,
        now: datetime,
    ) -> None:
        for acquisition in acquisitions:
            lobby = acquisition.lobby
            key = lobby_key(source, acquisition.match.id)
            if lobby is None or session.get(CollectedLobbyRow, key) is not None:
                continue
            payload = lobby.model_dump(mode="json")
            session.add(
                CollectedLobbyRow(
                    source_match_key=key,
                    source=source,
                    played_at=lobby.played_at.timestamp(),
                    acquired_at=now.timestamp(),
                    set_number=lobby.set_number,
                    queue_id=lobby.queue_id,
                    patch=lobby.patch,
                    payload=payload,
                    snapshot_hash=content_hash(payload),
                    normalization_version=LOBBY_NORMALIZATION_VERSION,
                )
            )
        if rank is not None:
            present = session.scalar(
                select(RankObservationRow.id).where(
                    RankObservationRow.player_id == player_id,
                    RankObservationRow.observed_at == rank.observed_at.timestamp(),
                )
            )
            if present is None:
                session.add(
                    RankObservationRow(
                        id=str(uuid4()),
                        player_id=player_id,
                        observed_at=rank.observed_at.timestamp(),
                        payload=rank.model_dump(mode="json"),
                    )
                )
        session.flush()
        ObservationRepository.prune_session(session, now)
        expired_ranks = (
            select(RankObservationRow.id)
            .where(RankObservationRow.player_id == player_id)
            .order_by(RankObservationRow.observed_at.desc(), RankObservationRow.id.desc())
            .offset(MAX_RANK_OBSERVATIONS)
        )
        session.execute(delete(RankObservationRow).where(RankObservationRow.id.in_(expired_ranks)))

    @staticmethod
    def prune_session(session: Session, now: datetime) -> None:
        cutoff = (now - timedelta(days=LOBBY_RETENTION_DAYS)).timestamp()
        session.execute(delete(CollectedLobbyRow).where(CollectedLobbyRow.acquired_at < cutoff))
        overflow = (
            select(CollectedLobbyRow.source_match_key)
            .order_by(
                CollectedLobbyRow.acquired_at.desc(), CollectedLobbyRow.source_match_key.desc()
            )
            .offset(MAX_COLLECTED_LOBBIES)
        )
        session.execute(
            delete(CollectedLobbyRow).where(CollectedLobbyRow.source_match_key.in_(overflow))
        )

    def prune(self) -> None:
        with self.database.sessions.begin() as session:
            self.prune_session(session, datetime.now(UTC))

    def known_keys(self, source: Source) -> set[str]:
        cutoff = (datetime.now(UTC) - timedelta(days=LOBBY_RETENTION_DAYS)).timestamp()
        with self.database.sessions() as session:
            return set(
                session.scalars(
                    select(CollectedLobbyRow.source_match_key).where(
                        CollectedLobbyRow.source == source, CollectedLobbyRow.acquired_at >= cutoff
                    )
                )
            )

    def lobbies(
        self, source: Source, set_number: int, queue_id: int, patch: str | None, limit: int = 500
    ) -> list[tuple[str, AnonymousLobby]]:
        if not 1 <= limit <= 500:
            raise ValueError("Lobby query exceeds the bounded sample")
        cutoff = (datetime.now(UTC) - timedelta(days=LOBBY_RETENTION_DAYS)).timestamp()
        query = select(CollectedLobbyRow).where(
            CollectedLobbyRow.source == source,
            CollectedLobbyRow.set_number == set_number,
            CollectedLobbyRow.queue_id == queue_id,
            CollectedLobbyRow.acquired_at >= cutoff,
        )
        if patch is not None:
            query = query.where(CollectedLobbyRow.patch == patch)
        with self.database.sessions() as session:
            return [
                (row.source_match_key, AnonymousLobby.model_validate(row.payload))
                for row in session.scalars(
                    query.order_by(
                        CollectedLobbyRow.played_at.desc(),
                        CollectedLobbyRow.source_match_key.desc(),
                    ).limit(limit)
                )
            ]

    def ranks(self, player_id: str) -> list[RankObservation]:
        with self.database.sessions() as session:
            return [
                RankObservation.model_validate(row.payload)
                for row in session.scalars(
                    select(RankObservationRow)
                    .where(RankObservationRow.player_id == player_id)
                    .order_by(RankObservationRow.observed_at.desc())
                    .limit(MAX_RANK_OBSERVATIONS)
                )
            ]
