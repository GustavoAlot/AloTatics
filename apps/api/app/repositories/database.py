import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
from sqlalchemy import JSON, Float, ForeignKey, Integer, String, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry, StaticPool


class Base(DeclarativeBase):
    pass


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


class AIExecutionRow(Base):
    __tablename__ = "ai_executions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.id"), index=True)
    created_at: Mapped[float] = mapped_column(Float, index=True)
    blocked_until: Mapped[float] = mapped_column(Float, default=0)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    session_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    request_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    input_manifest: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)


class AnalysisRow(Base):
    __tablename__ = "ai_analyses"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.id"), index=True)
    execution_id: Mapped[str | None] = mapped_column(
        ForeignKey("ai_executions.id"), nullable=True, unique=True
    )
    context_hash: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[float] = mapped_column(Float)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


class ConversationRow(Base):
    __tablename__ = "coach_conversations"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.id"), index=True)
    updated_at: Mapped[float] = mapped_column(Float, index=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


class CoachTurnRow(Base):
    __tablename__ = "coach_turns"
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("coach_conversations.id"), primary_key=True
    )
    request_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[float] = mapped_column(Float, index=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


class KnowledgeChunkRow(Base):
    __tablename__ = "knowledge_chunks"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(64), index=True)
    document_hash: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(100), index=True)
    dimensions: Mapped[int] = mapped_column(Integer)
    chunk_version: Mapped[str] = mapped_column(String(40))
    text: Mapped[str] = mapped_column(String(1000))
    embedding: Mapped[list[float]] = mapped_column(Vector().with_variant(JSON(), "sqlite"))


class EmbeddingExecutionRow(Base):
    __tablename__ = "embedding_executions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[float] = mapped_column(Float, index=True)
    blocked_until: Mapped[float] = mapped_column(Float, default=0)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


class QueryEmbeddingRow(Base):
    __tablename__ = "query_embeddings"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[float] = mapped_column(Float, index=True)
    embedding: Mapped[list[float]] = mapped_column(JSON)


class EvaluationRunRow(Base):
    __tablename__ = "evaluation_runs"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[float] = mapped_column(Float, index=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


def _configure_sqlite(connection: sqlite3.Connection, _: ConnectionPoolEntry) -> None:
    # PRAGMA foreign_keys is connection-local and cannot change inside a transaction.
    previous = connection.autocommit
    connection.autocommit = True
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
    finally:
        connection.autocommit = previous


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            hide_parameters=True,
            **({"poolclass": StaticPool} if ":memory:" in url else {}),
        )
        event.listen(engine, "connect", _configure_sqlite)
        return engine
    return create_engine(url, pool_pre_ping=True, hide_parameters=True)


def migrate(engine: Engine) -> None:
    configuration = Config()
    configuration.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[2] / "migrations")
    )
    with engine.begin() as connection:
        configuration.attributes["connection"] = connection
        command.upgrade(configuration, "head")


class Database:
    def __init__(self, url: str):
        self.engine = make_engine(url)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)

    def close(self) -> None:
        self.engine.dispose()
