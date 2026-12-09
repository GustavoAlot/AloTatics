import math
from datetime import UTC, datetime

from sqlalchemy import Select, delete, func, select, tuple_
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.infrastructure.database import Database
from app.modules.knowledge.corpus import CHUNK_VERSION, document_hash
from app.modules.knowledge.models import EmbeddingExecutionRow, KnowledgeChunkRow, QueryEmbeddingRow
from app.modules.knowledge.schemas import EmbeddingExecution, KnowledgeDocument


class KnowledgeRepository:
    def __init__(self, database: Database):
        self.database = database

    def recover_interrupted(self) -> None:
        with self.database.sessions.begin() as session:
            rows = session.scalars(
                select(EmbeddingExecutionRow).where(
                    EmbeddingExecutionRow.payload["status"].as_string() == "running"
                )
            )
            for row in rows:
                execution = EmbeddingExecution.model_validate(row.payload)
                execution.status = "failed"
                execution.error_code = "embedding_interrupted"
                row.payload = execution.model_dump(mode="json")

    def active(
        self, documents: list[KnowledgeDocument], settings: Settings
    ) -> list[KnowledgeChunkRow]:
        with self.database.sessions() as session:
            return list(session.scalars(self.statement(documents, settings)))

    @staticmethod
    def statement(
        documents: list[KnowledgeDocument], settings: Settings
    ) -> Select[KnowledgeChunkRow]:
        return select(KnowledgeChunkRow).where(
            KnowledgeChunkRow.model == settings.gemini_embedding_model,
            KnowledgeChunkRow.dimensions == settings.embedding_dimensions,
            KnowledgeChunkRow.chunk_version == CHUNK_VERSION,
            tuple_(KnowledgeChunkRow.document_id, KnowledgeChunkRow.document_hash).in_(
                [(document.id, document_hash(document)) for document in documents]
            ),
        )

    def rank(
        self,
        documents: list[KnowledgeDocument],
        settings: Settings,
        vector: list[float],
        top_k: int,
    ) -> list[tuple[KnowledgeChunkRow, float]]:
        if self.database.engine.dialect.name == "postgresql":
            distance = KnowledgeChunkRow.embedding.cosine_distance(vector)
            with self.database.sessions() as session:
                pg_rows = session.execute(
                    self.statement(documents, settings)
                    .add_columns(distance)
                    .order_by(distance, KnowledgeChunkRow.id)
                    .limit(top_k)
                )
                return [(row[0], 1 - float(row[1])) for row in pg_rows]
        rows = self.active(documents, settings)
        scored = [
            (row, sum(a * b for a, b in zip(row.embedding, vector, strict=True))) for row in rows
        ]
        return sorted(scored, key=lambda pair: (-pair[1], pair[0].id))[:top_k]

    def save_chunks(self, rows: list[KnowledgeChunkRow]) -> None:
        with self.database.sessions.begin() as session:
            for row in rows:
                session.merge(row)

    def query_vector(self, key: str, legacy_key: str | None = None) -> list[float] | None:
        with self.database.sessions.begin() as session:
            row = session.get(QueryEmbeddingRow, key)
            if row is None and legacy_key:
                previous = session.get(QueryEmbeddingRow, legacy_key)
                if previous and previous.created_at >= datetime.now(UTC).timestamp() - 86400:
                    self.trim_query_cache(session)
                    row = QueryEmbeddingRow(
                        id=key, created_at=previous.created_at, embedding=list(previous.embedding)
                    )
                    session.add(row)
            if row is None or row.created_at < datetime.now(UTC).timestamp() - 86400:
                return None
            return row.embedding

    @staticmethod
    def trim_query_cache(session: "Session") -> None:
        oldest = (
            select(QueryEmbeddingRow.id).order_by(QueryEmbeddingRow.created_at.desc()).offset(255)
        )
        session.execute(delete(QueryEmbeddingRow).where(QueryEmbeddingRow.id.in_(oldest)))

    def cache_query(self, key: str, vector: list[float]) -> None:
        with self.database.sessions.begin() as session:
            # Fixed small cache; store a hash, never free-text questions.
            self.trim_query_cache(session)
            session.merge(
                QueryEmbeddingRow(
                    id=key, created_at=datetime.now(UTC).timestamp(), embedding=vector
                )
            )

    def latest_execution(self) -> EmbeddingExecution | None:
        with self.database.sessions() as session:
            row = session.scalar(
                select(EmbeddingExecutionRow)
                .order_by(EmbeddingExecutionRow.created_at.desc())
                .limit(1)
            )
            return EmbeddingExecution.model_validate(row.payload) if row else None

    def reserve(self, execution: EmbeddingExecution, settings: Settings) -> None:
        now = datetime.now(UTC).timestamp()
        with self.database.sessions.begin() as session:
            blocked = session.scalar(select(func.max(EmbeddingExecutionRow.blocked_until))) or 0
            if blocked > now:
                raise AppError(
                    429,
                    "embedding_cooldown",
                    "Aguarde o intervalo do provedor de embeddings.",
                    math.ceil(blocked - now),
                )
            count = (
                session.scalar(
                    select(func.count())
                    .select_from(EmbeddingExecutionRow)
                    .where(EmbeddingExecutionRow.created_at >= now - 86400)
                )
                or 0
            )
            if count >= settings.embedding_max_calls_per_24h:
                raise AppError(
                    429,
                    "embedding_budget",
                    "O limite local de embeddings nas últimas 24 horas foi atingido.",
                )
            session.add(
                EmbeddingExecutionRow(
                    id=execution.id,
                    created_at=now,
                    blocked_until=0,
                    payload=execution.model_dump(mode="json"),
                )
            )

    def complete(self, execution: EmbeddingExecution, retry_after: int | None = None) -> None:
        with self.database.sessions.begin() as session:
            row = session.get(EmbeddingExecutionRow, execution.id)
            if row is None:
                raise AppError(
                    500, "embedding_execution_missing", "Registro de embedding indisponível."
                )
            row.payload = execution.model_dump(mode="json")
            if retry_after:
                row.blocked_until = datetime.now(UTC).timestamp() + retry_after
