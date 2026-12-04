from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class EmbeddedBatch:
    vectors: list[list[float]]
    input_tokens: int | None = None


class EmbeddingProvider(Protocol):
    async def embed(
        self, texts: list[str], task: Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]
    ) -> EmbeddedBatch: ...
    async def close(self) -> None: ...
