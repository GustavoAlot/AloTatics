from typing import Literal

import httpx2 as httpx
from google.genai import errors, types

from app.core.errors import AppError
from app.core.http import retry_seconds
from app.infrastructure.gemini import GeminiProvider
from app.modules.knowledge.ports import EmbeddedBatch
from app.modules.knowledge.vectors import normalize


class GeminiEmbeddingProvider(GeminiProvider):
    async def embed(
        self, texts: list[str], task: Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]
    ) -> EmbeddedBatch:
        try:
            result = await self.get_client().aio.models.embed_content(
                model=self.settings.gemini_embedding_model,
                contents=[
                    types.Content(role="user", parts=[types.Part.from_text(text=text)])
                    for text in texts
                ],
                config=types.EmbedContentConfig(
                    task_type=task,
                    output_dimensionality=self.settings.embedding_dimensions,
                ),
            )
        except errors.APIError as error:
            if error.code == 429:
                retry = (
                    error.response.headers.get("Retry-After")
                    if error.response is not None
                    else None
                )
                raise AppError(
                    429,
                    "embedding_quota",
                    "Cota de embeddings temporariamente indisponível.",
                    retry_seconds(retry),
                ) from None
            raise AppError(
                503,
                "embedding_provider_unavailable",
                "O provedor recusou a busca vetorial. "
                "Confira chave e modelo de embeddings no backend.",
            ) from None
        except (httpx.TimeoutException, TimeoutError):
            raise AppError(504, "embedding_timeout", "O embedding demorou demais.") from None
        except httpx.RequestError:
            raise AppError(
                503,
                "embedding_provider_unavailable",
                "Não foi possível conectar ao provedor de embeddings.",
            ) from None
        if result.truncated or len(result.embeddings or []) != len(texts):
            raise AppError(502, "embedding_invalid_batch", "O lote de embeddings está incompleto.")
        vectors = [
            normalize(item.values or [], self.settings.embedding_dimensions)
            for item in result.embeddings or []
        ]
        # embedContent usage differs from generateContent; only report supplied values.
        usage = result.usage_metadata
        tokens = usage.prompt_token_count if usage else None
        return EmbeddedBatch(vectors, tokens)
