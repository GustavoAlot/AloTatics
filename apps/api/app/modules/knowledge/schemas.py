from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.core.schemas import StrictModel


class KnowledgeDocument(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]{1,64}$")
    title: str = Field(min_length=1, max_length=150)
    source_url: str
    attribution: str
    authorization: str
    category: Literal["methodology", "fundamentals", "strategy", "patch"]
    language: Literal["pt-BR"] = "pt-BR"
    set_number: int | None = Field(default=None, ge=1)
    patch: str | None = None
    source_kind: Literal["authored", "official_summary", "provided_summary"]
    reviewed_at: str
    body: str = Field(min_length=50, max_length=6000)

    @field_validator("source_url")
    @classmethod
    def safe_url(cls, value: str) -> str:
        from urllib.parse import urlsplit

        if value.startswith("/knowledge#document-"):
            return value
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "teamfighttactics.leagueoflegends.com"
            or parsed.username
            or parsed.password
        ):
            raise ValueError("Use a curated official source or internal authored document")
        return value


class KnowledgeSearch(StrictModel):
    query: str = Field(min_length=3, max_length=500)
    set_number: int | None = Field(default=None, ge=1)
    patch: str | None = Field(default=None, max_length=100)
    top_k: int = Field(default=3, ge=1, le=5, strict=True)
    category: Literal["methodology", "fundamentals", "strategy", "patch"] | None = None


class KnowledgeHit(StrictModel):
    id: str
    document_id: str
    title: str
    source_url: str
    source_kind: str
    set_number: int | None
    patch: str | None
    text: str
    similarity: float | None
    content_hash: str
    retrieval_method: Literal["semantic", "lexical"] = "semantic"
    lexical_score: float | None = None


class SearchResult(StrictModel):
    status: Literal["ok", "no_evidence", "not_indexed", "unavailable"]
    hits: list[KnowledgeHit] = Field(default_factory=list)
    model: str | None
    dimensions: int
    query_cached: bool = False
    method: Literal["semantic", "lexical", "hybrid", "none"] = "semantic"
    fallback_reason: str | None = None
    limitation: str = (
        "Similaridade não comprova correção. A base é pequena e não cobre o meta atual."
    )


class EmbeddingExecution(StrictModel):
    id: str
    purpose: Literal["documents", "query"]
    model: str
    dimensions: int
    status: Literal["running", "success", "failed"]
    created_at: datetime
    latency_ms: int = 0
    input_tokens: int | None = None
    error_code: str | None = None


class KnowledgeState(StrictModel):
    enabled: bool
    model: str | None
    dimensions: int
    backend: Literal["sqlite_exact_cosine", "postgresql_pgvector"]
    documents: list[KnowledgeDocument]
    indexed_chunks: int
    expected_chunks: int
    ready: bool
    latest_execution: EmbeddingExecution | None
