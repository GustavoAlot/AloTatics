import asyncio
import json
import ssl
from typing import Any

import httpx2 as httpx
import pytest
from google import genai
from google.genai import types
from test_diagnosis import settings, valid_payload

from app.core.errors import AppError
from app.infrastructure.gemini import GeminiProvider
from app.modules.coach.tools import declarations
from app.modules.diagnostics.schemas import Diagnosis


def sdk_provider(monkeypatch: pytest.MonkeyPatch, handler: Any) -> GeminiProvider:
    original = genai.Client
    transport = httpx.MockTransport(handler)

    def factory(**kwargs: Any) -> genai.Client:
        options = kwargs["http_options"]
        assert options.retry_options.attempts == 1
        assert options.async_client_args["trust_env"] is False
        options.httpx_async_client = httpx.AsyncClient(transport=transport, trust_env=False)
        return original(**kwargs)

    monkeypatch.setattr(genai, "Client", factory)
    return GeminiProvider(settings())


def test_official_sdk_wire_contract_headers_schema_and_usage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.url.host == "generativelanguage.googleapis.com"
        assert request.headers["x-goog-api-key"] == "unit-test-secret"
        assert "unit-test-secret" not in str(request.url)
        body = json.loads(request.content)
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        assert body["generationConfig"]["maxOutputTokens"] == 8192
        assert body["generationConfig"]["responseJsonSchema"]["type"] == "object"
        assert body.get("tools", []) == []
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "role": "model",
                            "parts": [{"text": json.dumps(valid_payload())}],
                        },
                        "finishReason": "STOP",
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 180,
                    "candidatesTokenCount": 90,
                    "totalTokenCount": 270,
                },
                "modelVersion": "gemini-unit-test-snapshot",
            },
        )

    provider = sdk_provider(monkeypatch, handler)

    async def run() -> None:
        try:
            result = await provider.generate(
                "Instruções de teste", '{"evidence": []}', Diagnosis.model_json_schema()
            )
            assert result.usage.input_tokens == 180
            assert result.usage.output_tokens == 90
            assert result.usage.thinking_tokens is None
            assert result.actual_model == "gemini-unit-test-snapshot"
            assert result.finish_reason == "STOP"
            assert len(requests) == 1
        finally:
            await provider.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "status,code",
    [
        (400, "ai_configuration_error"),
        (401, "ai_configuration_error"),
        (403, "ai_configuration_error"),
        (404, "ai_model_unavailable"),
        (429, "ai_quota_exhausted"),
        (500, "ai_provider_unavailable"),
        (503, "ai_provider_unavailable"),
    ],
)
def test_sdk_errors_are_sanitized_and_not_retried(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, status: int, code: str
) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            status,
            json={"error": {"code": status, "message": "unit-test-secret sensitive message"}},
            headers={"Retry-After": "45"},
        )

    provider = sdk_provider(monkeypatch, handler)

    async def run() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await provider.generate("test", "test", Diagnosis.model_json_schema())
            assert captured.value.code == code
            assert "unit-test-secret" not in captured.value.message
            assert "sensitive message" not in captured.value.message
            assert '"event": "gemini_api_failure"' in caplog.text
            assert f'"http_status": {status}' in caplog.text
            assert "unit-test-secret" not in caplog.text
            assert "sensitive message" not in caplog.text
            assert len(calls) == 1
            if status == 429:
                assert captured.value.retry_after == 45
        finally:
            await provider.close()

    asyncio.run(run())


def test_transport_failure_logs_only_types_and_codes(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        certificate = ssl.SSLCertVerificationError(1, "unit-test-secret private text")
        certificate.verify_code = 20
        causes = ExceptionGroup(
            "unit-test-secret private text",
            [PermissionError(13, "unit-test-secret private text"), certificate],
        )
        raise httpx.ConnectError(
            "unit-test-secret https://private.invalid/?key=sensitive private text",
            request=request,
        ) from causes

    provider = sdk_provider(monkeypatch, handler)

    async def run() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await provider.generate("test", "test", Diagnosis.model_json_schema())
            assert captured.value.code == "ai_provider_unavailable"
            assert calls == 1
            assert "gemini_transport_failure" in caplog.text
            assert "PermissionError" in caplog.text
            assert "SSLCertVerificationError" in caplog.text
            assert "verify_code=20" in caplog.text
            for sensitive in ("unit-test-secret", "private.invalid", "sensitive", "private text"):
                assert sensitive not in caplog.text
                assert sensitive not in captured.value.message
        finally:
            await provider.close()

    asyncio.run(run())


def test_native_coach_roundtrip_preserves_call_ids_and_signatures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        assert request.headers["x-goog-api-key"] == "unit-test-secret"
        assert "unit-test-secret" not in str(request.url)
        assert body["generationConfig"]["maxOutputTokens"] == 2048
        assert "responseMimeType" not in body["generationConfig"]
        assert len(body["tools"][0]["functionDeclarations"]) == 6
        assert body["toolConfig"]["functionCallingConfig"]["mode"] == "ANY"
        if len(requests) == 1:
            parts = [
                {
                    "functionCall": {"name": "get_performance_summary", "args": {}, "id": "call-1"},
                    "thoughtSignature": "c2lnbmF0dXJl",
                }
            ]
        else:
            assert body["toolConfig"]["functionCallingConfig"]["allowedFunctionNames"] == [
                "finish_coaching"
            ]
            assert body["contents"][1]["parts"][0]["thoughtSignature"] == "c2lnbmF0dXJl"
            assert body["contents"][2]["role"] == "user"
            assert body["contents"][2]["parts"][0]["functionResponse"]["id"] == "call-1"
            parts = [{"functionCall": {"name": "finish_coaching", "args": {}}}]
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"role": "model", "parts": parts}, "finishReason": "STOP"}
                ]
            },
        )

    provider = sdk_provider(monkeypatch, handler)

    async def run() -> None:
        try:
            contents = [types.Content(role="user", parts=[types.Part.from_text(text="Resumo?")])]
            first = await provider.step("Teste", contents, declarations(), final_only=False)
            assert first.usage.total_tokens is None
            contents.extend(
                [
                    first.content,
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(
                                function_response=types.FunctionResponse(
                                    name="get_performance_summary",
                                    id="call-1",
                                    response={"match_count": 20},
                                )
                            )
                        ],
                    ),
                ]
            )
            second = await provider.step("Teste", contents, declarations(), final_only=True)
            assert second.content.parts[0].function_call.name == "finish_coaching"
            assert len(requests) == 2
        finally:
            await provider.close()

    asyncio.run(run())
