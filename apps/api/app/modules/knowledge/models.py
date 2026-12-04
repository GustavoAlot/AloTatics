from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
from sqlalchemy import JSON, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base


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
