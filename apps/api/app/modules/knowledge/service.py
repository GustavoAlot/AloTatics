import asyncio
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.knowledge.corpus import (
    CHUNK_VERSION,
    chunks,
    digest,
    document_hash,
    load_documents,
)
from app.modules.knowledge.lexical import LEXICAL_POLICY, lexical_hits
from app.modules.knowledge.models import KnowledgeChunkRow
from app.modules.knowledge.ports import EmbeddingProvider
from app.modules.knowledge.queries import QUERY_POLICY, legacy_query_cache_key, query_cache_key
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.schemas import (
    EmbeddingExecution,
    KnowledgeDocument,
    KnowledgeHit,
    KnowledgeSearch,
    KnowledgeState,
    SearchResult,
)
from app.modules.knowledge.vectors import normalize


class KnowledgeService:
    def __init__(
        self, repository: KnowledgeRepository, provider: EmbeddingProvider, settings: Settings
    ):
        self.repository, self.provider, self.settings = repository, provider, settings
        self.documents = load_documents()
        self.lock = asyncio.Lock()

    @property
    def enabled(self) -> bool:
        return bool(
            self.settings.enable_knowledge_embeddings
            and self.settings.gemini_embedding_model
            and self.settings.gemini_api_key.get_secret_value().strip()
            and self.settings.app_env != "production"
        )

    def state(self) -> KnowledgeState:
        count = len(self.repository.active(self.documents, self.settings))
        expected = sum(len(chunks(document)) for document in self.documents)
        return KnowledgeState(
            enabled=self.enabled,
            model=self.settings.gemini_embedding_model or None,
            dimensions=self.settings.embedding_dimensions,
            backend="postgresql_pgvector"
            if self.repository.database.engine.dialect.name == "postgresql"
            else "sqlite_exact_cosine",
            documents=self.documents,
            indexed_chunks=count,
            expected_chunks=expected,
            ready=count == expected and count > 0,
            latest_execution=self.repository.latest_execution(),
        )

    def signature(self) -> str:
        """Local cache dependency identity; reading it never embeds or searches."""
        import json

        return digest(
            json.dumps(
                {
                    "documents": sorted(document_hash(doc) for doc in self.documents),
                    "chunks": sorted(
                        row.id for row in self.repository.active(self.documents, self.settings)
                    ),
                    "model": self.settings.gemini_embedding_model,
                    "dimensions": self.settings.embedding_dimensions,
                    "chunk_version": CHUNK_VERSION,
                    "threshold": self.settings.knowledge_min_similarity,
                    "enabled": self.enabled,
                    "query_policy": QUERY_POLICY,
                    "fallback_policy": LEXICAL_POLICY,
                    "partial_index_policy": "reciprocal-rank-fusion-v1",
                },
                sort_keys=True,
            )
        )

    async def embedded(self, texts: list[str], purpose: str) -> list[list[float]]:
        if not self.enabled:
            raise AppError(503, "embedding_disabled", "Configure e habilite embeddings no backend.")
        execution = EmbeddingExecution(
            id=str(uuid4()),
            purpose="documents" if purpose == "documents" else "query",
            model=self.settings.gemini_embedding_model,
            dimensions=self.settings.embedding_dimensions,
            status="running",
            created_at=datetime.now(UTC),
        )
        await run_in_threadpool(self.repository.reserve, execution, self.settings)
        started = perf_counter()
        retry = None
        try:
            async with asyncio.timeout(self.settings.ai_timeout_seconds):
                batch = await self.provider.embed(
                    texts, "RETRIEVAL_DOCUMENT" if purpose == "documents" else "RETRIEVAL_QUERY"
                )
            execution.input_tokens = batch.input_tokens
            if len(batch.vectors) != len(texts):
                raise AppError(
                    502, "embedding_invalid_batch", "O lote de embeddings está incompleto."
                )
            vectors = [
                normalize(vector, self.settings.embedding_dimensions) for vector in batch.vectors
            ]
            execution.status = "success"
        except BaseException as error:
            execution.status = "failed"
            execution.error_code = error.code if isinstance(error, AppError) else "embedding_failed"
            retry = error.retry_after if isinstance(error, AppError) else None
            if isinstance(error, asyncio.CancelledError):
                raise
            if isinstance(error, AppError):
                raise
            raise AppError(
                503, "embedding_failed", "Não foi possível concluir o embedding."
            ) from None
        finally:
            execution.latency_ms = max(0, round((perf_counter() - started) * 1000))
            await run_in_threadpool(self.repository.complete, execution, retry)
        return vectors

    async def index(self) -> KnowledgeState:
        if self.lock.locked():
            raise AppError(
                429, "knowledge_busy", "A busca vetorial está ocupada. Tente novamente.", 3
            )
        async with self.lock:
            existing = {
                row.id
                for row in await run_in_threadpool(
                    self.repository.active, self.documents, self.settings
                )
            }
            pending = []
            for document in self.documents:
                for text in chunks(document):
                    key = digest(
                        f"{document.id}:{document_hash(document)}:{text}:{CHUNK_VERSION}:{self.settings.gemini_embedding_model}:{self.settings.embedding_dimensions}"
                    )
                    if key not in existing:
                        pending.append((key, document, text))
            if not pending:
                return await run_in_threadpool(self.state)
            if len(pending) > 50:
                raise AppError(
                    422,
                    "knowledge_corpus_limit",
                    "Reduza a base curada para até 50 novos trechos por indexação.",
                )
            vectors = await self.embedded(
                [f"{document.title}\n{text}" for _, document, text in pending], "documents"
            )
            rows = [
                KnowledgeChunkRow(
                    id=key,
                    document_id=document.id,
                    document_hash=document_hash(document),
                    model=self.settings.gemini_embedding_model,
                    dimensions=self.settings.embedding_dimensions,
                    chunk_version=CHUNK_VERSION,
                    text=text,
                    embedding=vector,
                )
                for (key, document, text), vector in zip(pending, vectors, strict=True)
            ]
            await run_in_threadpool(self.repository.save_chunks, rows)
            return await run_in_threadpool(self.state)

    def local_search(
        self,
        query: KnowledgeSearch,
        documents: list[KnowledgeDocument],
        reason: str,
        *,
        query_cached: bool = False,
    ) -> SearchResult:
        hits = lexical_hits(query.query, documents, query.top_k)
        return SearchResult(
            status="ok" if hits else "no_evidence",
            hits=hits,
            model=None,
            dimensions=0,
            method="lexical",
            fallback_reason=reason,
            query_cached=query_cached,
            limitation=(
                "Busca local por palavras em textos curados; a pontuação não mede "
                "similaridade semântica nem correção. A base não cobre o meta atual."
            ),
        )

    async def search(self, query: KnowledgeSearch) -> SearchResult:
        base = dict(
            model=self.settings.gemini_embedding_model or None,
            dimensions=self.settings.embedding_dimensions,
        )
        # A patch-scoped document requires both an explicit matching patch AND matching set.
        eligible = [
            document
            for document in self.documents
            if (document.set_number is None or document.set_number == query.set_number)
            and (query.category is None or document.category == query.category)
            and (
                document.patch is None
                or (document.patch == query.patch and document.set_number == query.set_number)
            )
        ]
        rows = await run_in_threadpool(self.repository.active, eligible, self.settings)
        if not eligible:
            return SearchResult(status="no_evidence", method="none", **base)
        partial_index = len(rows) != sum(len(chunks(document)) for document in eligible)
        if not rows:
            return self.local_search(query, eligible, "not_indexed")
        if not self.enabled:
            return self.local_search(query, eligible, "embedding_disabled")
        if self.lock.locked():
            return self.local_search(query, eligible, "knowledge_busy")
        async with self.lock:
            cache_key = query_cache_key(
                query.query,
                self.settings.gemini_embedding_model,
                self.settings.embedding_dimensions,
            )
            previous_key = legacy_query_cache_key(
                query.query,
                self.settings.gemini_embedding_model,
                self.settings.embedding_dimensions,
            )
            vector = await run_in_threadpool(self.repository.query_vector, cache_key, previous_key)
            cached = vector is not None
            if vector is None:
                try:
                    vector = (await self.embedded([query.query], "query"))[0]
                except AppError as error:
                    return self.local_search(query, eligible, error.code)
                await run_in_threadpool(self.repository.cache_query, cache_key, vector)
            ranked = await run_in_threadpool(
                self.repository.rank, eligible, self.settings, vector, query.top_k
            )
            documents = {document.id: document for document in eligible}
            hits = []
            for row, score in ranked:
                if score < self.settings.knowledge_min_similarity:
                    continue
                document = documents[row.document_id]
                hits.append(
                    KnowledgeHit(
                        id=row.id,
                        document_id=document.id,
                        title=document.title,
                        source_url=document.source_url,
                        source_kind=document.source_kind,
                        set_number=document.set_number,
                        patch=document.patch,
                        text=row.text,
                        similarity=round(max(-1, min(1, score)), 6),
                        content_hash=digest(row.text),
                    )
                )
            if not hits:
                return self.local_search(
                    query, eligible, "semantic_no_evidence", query_cached=cached
                )
            if partial_index:
                # Fuse ranks, never compare a cosine value with a lexical score.
                # Both branches apply the exact same set/patch/category filters.
                lexical = lexical_hits(query.query, eligible, query.top_k)
                scores: dict[str, float] = {}
                candidates: dict[str, KnowledgeHit] = {}
                for branch in (hits, lexical):
                    for rank, hit in enumerate(branch, 1):
                        key = f"{hit.document_id}:{hit.content_hash}"
                        scores[key] = scores.get(key, 0.0) + 1 / (60 + rank)
                        candidates.setdefault(key, hit)
                merged = sorted(candidates, key=lambda key: (-scores[key], key))[: query.top_k]
                return SearchResult(
                    status="ok",
                    hits=[candidates[key] for key in merged],
                    query_cached=cached,
                    method="hybrid",
                    fallback_reason="partial_index",
                    limitation="Índice parcial: busca vetorial e por palavras combinadas por "
                    "posição, sem comparar suas pontuações. Similaridade não comprova correção.",
                    **base,
                )
            return SearchResult(status="ok", hits=hits, query_cached=cached, **base)
