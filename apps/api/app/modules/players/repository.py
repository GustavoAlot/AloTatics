from datetime import UTC, datetime

from sqlalchemy import select

from app.core.errors import AppError
from app.core.provenance import NORMALIZATION_VERSION, content_hash
from app.infrastructure.database import Database
from app.modules.players.models import MatchRow, PlayerRow
from app.modules.players.observations import ObservationRepository
from app.modules.players.schemas import Match, MatchAcquisition, Player, ResolvedPlayer, SyncResult


class MatchRepository:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def profile(row: PlayerRow) -> Player:
        return Player.model_validate(
            {
                key: getattr(row, key)
                for key in ("id", "source", "region", "game_name", "tag_line", "rank")
            }
        )

    def players(self, source: str) -> list[Player]:
        with self.database.sessions() as session:
            return [
                self.profile(row)
                for row in session.scalars(
                    select(PlayerRow)
                    .where(PlayerRow.source == source)
                    .order_by(PlayerRow.game_name)
                )
            ]

    def load(self, player_id: str) -> tuple[Player, list[Match], datetime, int]:
        with self.database.sessions() as session:
            row = session.get(PlayerRow, player_id)
            if row is None:
                raise AppError(
                    404, "player_not_found", "Perfil não encontrado. Carregue um perfil primeiro."
                )
            matches = [
                Match.model_validate(item.payload)
                for item in session.scalars(
                    select(MatchRow)
                    .where(MatchRow.player_id == player_id)
                    .order_by(MatchRow.played_at.desc(), MatchRow.match_id.desc())
                )
            ]
            return (
                self.profile(row),
                matches,
                datetime.fromtimestamp(row.synced_at, UTC),
                row.sync_limit,
            )

    def save(
        self,
        resolved: ResolvedPlayer,
        matches: list[Match],
        limit: int,
        acquisitions: list[MatchAcquisition] | None = None,
    ) -> SyncResult:
        player = resolved.profile
        now = datetime.now(UTC)
        with self.database.sessions.begin() as session:
            session.merge(
                PlayerRow(
                    **player.model_dump(),
                    puuid=resolved.puuid,
                    synced_at=now.timestamp(),
                    sync_limit=limit,
                )
            )
            session.flush()
            added = 0
            for match in matches:
                if session.get(MatchRow, (player.id, match.id)) is not None:
                    continue
                session.add(
                    MatchRow(
                        player_id=player.id,
                        match_id=match.id,
                        played_at=match.played_at.timestamp(),
                        patch=match.patch,
                        set_number=match.set_number,
                        queue_id=match.queue_id,
                        payload=match.model_dump(mode="json"),
                        acquired_at=now.timestamp(),
                        normalization_version=NORMALIZATION_VERSION,
                        snapshot_hash=content_hash(match.model_dump(mode="json")),
                    )
                )
                added += 1
            ObservationRepository.record(
                session,
                player.id,
                player.source,
                acquisitions or [],
                resolved.rank_observation,
                now,
            )
        _, stored, _, _ = self.load(player.id)
        return SyncResult(
            player=player, new_matches=added, total_matches=len(stored), cached=False, synced_at=now
        )
