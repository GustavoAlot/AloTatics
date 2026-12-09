import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from test_diagnosis import seed, settings, valid_payload

from app.core.errors import AppError
from app.main import create_app
from app.modules.generation.models import AIExecutionRow
from app.modules.generation.ports import PROBE_JSON_SCHEMA, ConnectivityRequest, Generation
from app.modules.generation.schemas import TokenUsage


class Probe:
    def __init__(self, failure: AppError | None = None):
        self.calls = 0
        self.failure = failure
        self.requests: list[ConnectivityRequest] = []

    async def probe(self, request: ConnectivityRequest | None = None) -> Generation:
        request = request or ConnectivityRequest()
        self.calls += 1
        self.requests.append(request)
        if self.failure:
            raise self.failure
        text = (
            "OK"
            if request.schema is None
            else json.dumps(
                {"status": "OK"} if request.schema == PROBE_JSON_SCHEMA else valid_payload()
            )
        )
        return Generation(
            text,
            TokenUsage(input_tokens=8, output_tokens=1, total_tokens=9),
            "test-probe",
            "STOP",
        )

    async def close(self) -> None:
        pass


def test_default_probe_shares_the_diagnostic_sdk_client() -> None:
    app = create_app(settings())
    with TestClient(app):
        assert app.state.provider_check.provider is app.state.diagnosis_service.provider


@pytest.mark.parametrize("mode", ["plain", "json"])
@pytest.mark.parametrize(
    "global_cap,session_cap,code",
    [
        (1, 20, "ai_budget_exhausted"),
        (100, 1, "ai_session_budget"),
    ],
)
def test_probe_uses_normal_persistent_accounting(
    global_cap: int, session_cap: int, code: str, mode: str
) -> None:
    provider = Probe()
    app = create_app(
        settings(ai_max_calls_per_24h=global_cap, ai_session_max_calls_per_24h=session_cap),
        connectivity_provider=provider,
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        seed(client)
        assert app.state.provider_check.lock is app.state.coach_service.lock
        first = client.post("/api/internal/provider-check", json={"mode": mode})
        assert first.status_code == 200, first.text
        assert first.json()["usage"]["total_tokens"] == 9
        assert first.json()["prompt_id"] == "provider-connectivity-check"
        assert "response_text" not in first.json()
        assert client.post("/api/internal/provider-check", json={}).json()["error"]["code"] == code
        assert provider.calls == 1
        with app.state.database.sessions() as session:
            row = session.scalar(select(AIExecutionRow))
            assert row.input_manifest["tools"] is False
            assert row.input_manifest["json_schema"] == (mode == "json")
            assert row.request_id == first.headers["X-Request-ID"]


def test_probe_failure_is_counted_and_cooldown_blocks_another_call() -> None:
    provider = Probe(AppError(503, "ai_provider_unavailable", "Temporary failure", 30))
    app = create_app(settings(), connectivity_provider=provider)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        seed(client)
        assert client.post("/api/internal/provider-check", json={}).status_code == 503
        assert (
            client.post("/api/internal/provider-check", json={}).json()["error"]["code"]
            == "ai_cooldown"
        )
        with app.state.database.sessions() as session:
            row = session.scalar(select(AIExecutionRow))
            assert row.payload["status"] == "failed"
            assert row.blocked_until > row.created_at
            assert row.payload["usage"]["total_tokens"] is None
        assert provider.calls == 1


def test_named_experiments_isolate_context_schema_and_output_without_personal_data() -> None:
    provider = Probe()
    app = create_app(settings(ai_max_output_tokens=8192), connectivity_provider=provider)
    modes = [
        "json",
        "json_controls",
        "json_large_output",
        "diagnosis_small",
        "diagnosis_status",
        "diagnosis_full",
        "diagnosis_short",
        "diagnosis_flat",
    ]
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        seed(client)
        for mode in modes:
            result = client.post("/api/internal/provider-check", json={"mode": mode})
            assert result.status_code == 200, result.text
        plain, controls, large, small, status, full, short, flat = provider.requests
        assert plain.text == controls.text == large.text
        assert plain.max_output_tokens == controls.max_output_tokens == 64
        assert not plain.generation_controls and controls.generation_controls
        assert large.max_output_tokens == full.max_output_tokens == 8192
        assert small.schema == full.schema == short.schema
        assert len(small.text) < len(full.text)
        assert status.text == full.text == short.text
        assert status.system == small.system == full.system == short.system
        assert status.schema == PROBE_JSON_SCHEMA
        assert short.max_output_tokens == 4096
        assert flat.text == full.text and flat.system == full.system
        assert flat.max_output_tokens == full.max_output_tokens
        assert "$ref" not in json.dumps(flat.schema) and "$defs" not in json.dumps(flat.schema)
        assert flat.schema["properties"]["training_plan"]["minItems"] == 1
        for request in provider.requests:
            assert "puuid" not in request.text and "demo-luna" not in request.text
        with app.state.database.sessions() as session:
            rows = list(session.scalars(select(AIExecutionRow)))
            assert len(rows) == len(modes)
            assert all(row.input_manifest["retrieval"] is False for row in rows)
        assert (
            client.post("/api/internal/provider-check", json={"mode": "arbitrary"}).status_code
            == 422
        )
        assert provider.calls == len(modes)


def test_probe_rejects_parameters_and_remote_requests_without_a_call() -> None:
    provider = Probe()
    app = create_app(settings(), connectivity_provider=provider)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        seed(client)
        assert (
            client.post("/api/internal/provider-check", json={"model": "other"}).status_code == 422
        )
        assert (
            client.post(
                "/api/internal/provider-check", json={}, headers={"Origin": "https://example.com"}
            ).status_code
            == 403
        )
        assert provider.calls == 0
        assert client.post("/api/lab/provider-check", json={}).status_code == 404
    with TestClient(create_app(settings(), connectivity_provider=provider)) as client:
        assert client.post("/api/internal/provider-check", json={}).status_code == 403
        with client.app.state.database.sessions() as session:
            assert session.scalar(select(func.count()).select_from(AIExecutionRow)) == 0
