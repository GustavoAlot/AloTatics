from dataclasses import dataclass
from typing import Literal, Protocol

from app.modules.knowledge.schemas import KnowledgeSearch, SearchResult


@dataclass(frozen=True)
class EmbeddedBatch:
    vectors: list[list[float]]
    input_tokens: int | None = None


class EmbeddingProvider(Protocol):
    async def embed(
        self, texts: list[str], task: Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]
    ) -> EmbeddedBatch: ...
    async def close(self) -> None: ...


class KnowledgeRetriever(Protocol):
    def signature(self) -> str: ...
    async def search(self, query: KnowledgeSearch) -> SearchResult: ...
