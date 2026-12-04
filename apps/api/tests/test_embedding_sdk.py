import asyncio
import json
from typing import Any

import httpx2 as httpx
import pytest
from test_gemini_sdk import sdk_provider

from app.core.errors import AppError
from app.modules.knowledge.providers.gemini import GeminiEmbeddingProvider


def test_embedding_sdk_batch_wire_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        assert request.headers["x-goog-api-key"] == "unit-test-secret"
        assert "unit-test-secret" not in str(request.url)
        assert request.url.path.endswith(":batchEmbedContents")
        body = json.loads(request.content)
        assert len(body["requests"]) == 2
        for item in body["requests"]:
            assert item["taskType"] == "RETRIEVAL_DOCUMENT"
            assert item["outputDimensionality"] == 768
        return httpx.Response(200, json={"embeddings": [{"values": [1] + [0] * 767}] * 2})

    base = sdk_provider(monkeypatch, handler)
    base.settings.gemini_embedding_model = "gemini-embedding-unit-test"
    provider = GeminiEmbeddingProvider(base.settings, client=base.get_client())

    async def run() -> None:
        try:
            result = await provider.embed(
                ["Texto autoral um", "Texto autoral dois"], "RETRIEVAL_DOCUMENT"
            )
            assert result.input_tokens is None and len(result.vectors) == 2
            assert len(calls) == 1
        finally:
            await provider.close()

    asyncio.run(run())


@pytest.mark.parametrize("status", [400, 403, 404, 429, 503])
def test_embedding_errors_sanitized_without_hidden_retry(
    monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    calls: list[Any] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            status,
            json={"error": {"code": status, "message": "unit-test-secret"}},
            headers={"Retry-After": "30"},
        )

    base = sdk_provider(monkeypatch, handler)
    base.settings.gemini_embedding_model = "gemini-embedding-unit-test"
    provider = GeminiEmbeddingProvider(base.settings, client=base.get_client())

    async def run() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await provider.embed(["Consulta"], "RETRIEVAL_QUERY")
            assert "unit-test-secret" not in captured.value.message and len(calls) == 1
            if status == 429:
                assert captured.value.retry_after == 30
        finally:
            await provider.close()

    asyncio.run(run())
