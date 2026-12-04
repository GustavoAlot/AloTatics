from sqlalchemy import JSON, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base


class PlayerRow(Base):
    __tablename__ = "players"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(8), index=True)
    puuid: Mapped[str] = mapped_column(String(200))
    region: Mapped[str] = mapped_column(String(8))
    game_name: Mapped[str] = mapped_column(String(64))
    tag_line: Mapped[str] = mapped_column(String(16))
    rank: Mapped[str | None] = mapped_column(String(100), nullable=True)
    synced_at: Mapped[float] = mapped_column(Float)
    sync_limit: Mapped[int] = mapped_column(Integer)


class MatchRow(Base):
    __tablename__ = "player_matches"
    player_id: Mapped[str] = mapped_column(ForeignKey("players.id"), primary_key=True)
    match_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    played_at: Mapped[float] = mapped_column(Float, index=True)
    patch: Mapped[str] = mapped_column(String(100))
    set_number: Mapped[int] = mapped_column(Integer)
    queue_id: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    acquired_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    normalization_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    snapshot_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
