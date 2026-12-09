from sqlalchemy import (
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base


class MetaRunRow(Base):
    __tablename__ = "meta_collection_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    updated_at: Mapped[float] = mapped_column(Float, index=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    checkpoint: Mapped[dict[str, object]] = mapped_column(JSON)


class MetaLobbyRow(Base):
    __tablename__ = "meta_lobbies"
    __table_args__ = (Index("ix_meta_lobby_scope", "set_number", "patch", "played_at"),)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    acquired_at: Mapped[float] = mapped_column(Float)
    played_at: Mapped[float] = mapped_column(Float)
    set_number: Mapped[int] = mapped_column(Integer)
    patch: Mapped[str] = mapped_column(String(100))
    snapshot_hash: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


class MetaSnapshotRow(Base):
    __tablename__ = "meta_snapshots"
    __table_args__ = (
        Index("ix_meta_snapshot_scope", "set_number", "patch", "computed_at"),
        Index("ix_meta_snapshot_state", "state", "set_number", "patch", "computed_at"),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    state: Mapped[str] = mapped_column(String(16), default="published", server_default="published")
    set_number: Mapped[int] = mapped_column(Integer)
    patch: Mapped[str] = mapped_column(String(100))
    computed_at: Mapped[float] = mapped_column(Float)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    lineage: Mapped[dict[str, object]] = mapped_column(JSON)


class MetaGroupRow(Base):
    __tablename__ = "meta_stat_groups"
    __table_args__ = (
        Index("ix_meta_group_query", "snapshot_id", "view", "window", "count"),
        Index("ix_meta_group_character", "snapshot_id", "view", "window", "character_id", "count"),
        Index("ix_meta_group_core", "snapshot_id", "view", "window", "composition_key", "count"),
        Index("ix_meta_group_trait", "snapshot_id", "view", "window", "trait_id", "count"),
    )
    snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("meta_snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    view: Mapped[str] = mapped_column(String(20), primary_key=True)
    window: Mapped[str] = mapped_column(String(10), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    character_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stars: Mapped[int] = mapped_column(Integer)
    cost: Mapped[int | None] = mapped_column(Integer, nullable=True)
    composition_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trait_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    unit_present: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    count: Mapped[int] = mapped_column(Integer)
    placement_sum: Mapped[int] = mapped_column(Integer)
    wins: Mapped[int] = mapped_column(Integer)
    top_four: Mapped[int] = mapped_column(Integer)
    details: Mapped[dict[str, object]] = mapped_column(JSON)


class MetaCandidateRow(Base):
    __tablename__ = "meta_candidates"
    __table_args__ = (
        UniqueConstraint("run_id", "match_id", name="uq_meta_candidate_game"),
        Index("ix_meta_candidate_source", "source_key", "status"),
    )
    run_id: Mapped[str] = mapped_column(
        ForeignKey("meta_collection_runs.id", ondelete="CASCADE"), primary_key=True
    )
    ordinal: Mapped[int] = mapped_column(Integer, primary_key=True)
    match_id: Mapped[str] = mapped_column(String(64))
    source_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="pending", server_default="pending")


class MetaSnapshotSourceRow(Base):
    __tablename__ = "meta_snapshot_sources"
    __table_args__ = (
        Index("ix_meta_source_page", "snapshot_id", "played_at", "source_key"),
        Index("ix_meta_source_key", "source_key"),
    )
    snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("meta_snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    source_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_hash: Mapped[str] = mapped_column(String(64))
    played_at: Mapped[float] = mapped_column(Float)


class MetaJobRow(Base):
    __tablename__ = "meta_jobs"
    __table_args__ = (Index("ix_meta_job_claim", "status", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16))
    active_slot: Mapped[str | None] = mapped_column(String(16), nullable=True, unique=True)
    run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[float] = mapped_column(Float)
    updated_at: Mapped[float] = mapped_column(Float)
    claimed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    request: Mapped[dict[str, object]] = mapped_column(JSON)
    result: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
