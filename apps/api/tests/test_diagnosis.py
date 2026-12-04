import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app
from app.modules.analytics.service import build_dashboard
from app.modules.diagnostics.context import build_context
from app.modules.diagnostics.schemas import DiagnosisQuery
from app.modules.diagnostics.validation import validate_diagnosis
from app.modules.generation.ports import Generation
from app.modules.generation.schemas import TokenUsage
from app.modules.players.providers.demo import DemoMatchProvider


def valid_payload() -> dict[str, Any]:
    return {
        "summary": "A amostra permite revisar padrões de colocação, sem confirmar suas causas.",
        "strengths": [
            {
                "title": "Resultados observados",
                "description": "Revise a taxa de Top 4 desta amostra.",
                "evidence_ids": ["metric.top_four_rate"],
                "confidence": "moderate",
            }
        ],
        "weaknesses": [],
        "observations": [],
        "hypotheses": [],
        "recommendations": [
            {
                "title": "Revisar resultados",
                "action": "Compare suas anotações de partidas concluídas com o histórico.",
                "evidence_ids": ["sample"],
            }
        ],
        "training_plan": [
            {
                "focus": "Revisão pós-partida",
                "exercise": "Anote o que lembra da partida e separe fatos de hipóteses.",
                "success_criterion": "Registrar uma observação verificável e um dado ausente.",
                "duration_minutes": 15,
                "evidence_ids": ["sample"],
            }
        ],
        "limitations": ["O histórico final não reconstrói decisões por rodada."],
    }


class FakeProvider:
    """Controlled test double, never used by application/demo runtime."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.response = Generation(
            json.dumps(valid_payload()),
            TokenUsage(input_tokens=100, output_tokens=50, total_tokens=150),
            "gemini-unit-test-version",
            "STOP",
        )
        self.failure: Exception | None = None
        self.delay: float = 0

    async def generate(self, system: str, context: str, schema: dict[str, Any]) -> Generation:
        self.calls.append(context)
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.failure:
            raise self.failure
        return self.response

    async def close(self) -> None:
        pass


def settings(**values: Any) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        enable_ai_generation=True,
        gemini_api_key=SecretStr("unit-test-secret"),
        gemini_chat_model="gemini-unit-test",
        database_url="sqlite+pysqlite:///:memory:",
        ai_min_interval_seconds=0,
        **values,
    )


def seed(client: TestClient, count: int = 20) -> str:
    response = client.post(
        "/api/players/sync",
        json={
            "provider": "demo",
            "game_name": "Luna Estratégica",
            "tag_line": "DEMO",
            "limit": count,
        },
    )
    assert response.status_code == 200
    return response.json()["player"]["id"]


@pytest.fixture
def ai_client() -> Iterator[tuple[TestClient, FakeProvider, str]]:
    provider = FakeProvider()
    application = create_app(settings(), ai_provider=provider)
    with TestClient(
        application, base_url="http://localhost", client=("127.0.0.1", 12345)
    ) as client:
        yield client, provider, seed(client)


def test_generate_persist_and_reuse_identical_context(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    path = f"/api/players/{player_id}/diagnosis"
    before = client.get(path).json()
    assert before["report"] is None
    assert provider.calls == []
    first = client.post(path, json={"limit": 20})
    assert first.status_code == 200, first.text
    report = first.json()["report"]
    assert report["sample_size"] == 20
    assert report["source"] == "demo"
    assert report["execution"]["usage"]["input_tokens"] == 100
    assert report["execution"]["usage"]["thinking_tokens"] is None
    assert report["execution"]["actual_model"] == "gemini-unit-test-version"
    assert report["execution"]["status"] == "success"
    second = client.post(path, json={"limit": 20})
    assert second.json()["cached"] is True
    assert second.json()["report"]["id"] == report["id"]
    assert len(provider.calls) == 1
    assert client.get(path).json()["report"]["id"] == report["id"]


def test_model_context_excludes_identity_and_real_match_identifiers(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    client.post(f"/api/players/{player_id}/diagnosis", json={})
    context = provider.calls[0]
    for private in [
        "Luna",
        "Estratégica",
        "demo-luna",
        "DEMO_LUNA",
        "unit-test-secret",
        "puuid",
        "game_name",
        "played_at",
    ]:
        assert private not in context
    evidence = json.loads(context)["evidence"]
    assert len([e for e in evidence if e["id"].startswith("recent.")]) == 3
    assert (
        next(e for e in evidence if e["id"] == "metric.top_four_rate")["data"]["value"] is not None
    )


def test_failed_validation_preserves_previous_report_and_records_actual_usage(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    path = f"/api/players/{player_id}/diagnosis"
    report_id = client.post(path, json={}).json()["report"]["id"]
    provider.response = Generation(
        "not JSON", TokenUsage(input_tokens=22, output_tokens=3), "gemini-test", "STOP"
    )
    response = client.post(path, json={"refresh": True})
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "ai_invalid_output"
    after = client.get(path).json()
    assert after["report"]["id"] == report_id
    assert after["latest_execution"]["status"] == "failed"
    assert after["latest_execution"]["usage"]["input_tokens"] == 22
    assert len(provider.calls) == 2


@pytest.mark.parametrize(
    "reason,code", [("MAX_TOKENS", "ai_output_truncated"), ("SAFETY", "ai_output_blocked")]
)
def test_truncated_or_blocked_outputs_are_not_published(
    ai_client: tuple[TestClient, FakeProvider, str], reason: str, code: str
) -> None:
    client, provider, player_id = ai_client
    provider.response = Generation(
        json.dumps(valid_payload()), TokenUsage(output_tokens=15), None, reason
    )
    path = f"/api/players/{player_id}/diagnosis"
    result = client.post(path, json={})
    assert result.status_code == 502
    assert result.json()["error"]["code"] == code
    state = client.get(path).json()
    assert state["report"] is None
    assert state["latest_execution"]["usage"]["output_tokens"] == 15


def test_quota_failure_sets_durable_cooldown(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    provider.failure = AppError(429, "ai_quota_exhausted", "Cota indisponível.", 60)
    path = f"/api/players/{player_id}/diagnosis"
    assert client.post(path, json={}).status_code == 429
    again = client.post(path, json={})
    assert again.status_code == 429
    assert again.json()["error"]["code"] == "ai_cooldown"
    assert len(provider.calls) == 1
    assert int(again.headers["Retry-After"]) >= 59


def test_local_call_budget_applies_to_refreshes_and_persists(tmp_path: Path) -> None:
    provider = FakeProvider()
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'ai.db').as_posix()}"
    config = settings().model_copy(
        update={"database_url": SecretStr(db_url), "ai_max_calls_per_24h": 1}
    )
    for iteration in range(2):
        application = create_app(config, ai_provider=provider)
        with TestClient(
            application, base_url="http://localhost", client=("127.0.0.1", 12345)
        ) as client:
            player_id = seed(client)
            path = f"/api/players/{player_id}/diagnosis"
            result = client.post(path, json={"refresh": bool(iteration)})
            if iteration == 0:
                assert result.status_code == 200
            else:
                assert result.status_code == 429
                assert result.json()["error"]["code"] == "ai_budget_exhausted"
    assert len(provider.calls) == 1


def test_no_key_state_is_honest_and_core_dashboard_still_works() -> None:
    provider = FakeProvider()
    config = settings().model_copy(update={"gemini_api_key": SecretStr("")})
    with TestClient(
        create_app(config, ai_provider=provider),
        base_url="http://localhost",
        client=("127.0.0.1", 12345),
    ) as client:
        player_id = seed(client)
        path = f"/api/players/{player_id}/diagnosis"
        assert client.get(path).json()["capability"]["reason"] == "missing_key"
        assert client.post(path, json={}).status_code == 503
        assert client.get(f"/api/players/{player_id}/dashboard").status_code == 200
    assert provider.calls == []


def test_no_eligible_games_do_not_call_the_model(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    result = client.post(f"/api/players/{player_id}/diagnosis", json={"queue_id": 1090})
    assert result.status_code == 422
    assert result.json()["error"]["code"] == "ai_insufficient_data"
    assert provider.calls == []


def test_filter_change_marks_previous_analysis_stale(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, _, player_id = ai_client
    path = f"/api/players/{player_id}/diagnosis"
    client.post(path, json={"limit": 20})
    assert client.get(path + "?limit=10").json()["stale"] is True
    assert client.get(path + "?limit=20").json()["stale"] is False
    assert client.get(path + "?limit=15").status_code == 422


def test_unexpected_provider_failure_does_not_leak_exception_or_secret(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    provider.failure = RuntimeError("unit-test-secret and internal stack")
    result = client.post(f"/api/players/{player_id}/diagnosis", json={})
    assert result.status_code == 503
    assert "unit-test-secret" not in result.text
    assert "internal stack" not in result.text


def test_timeout_is_recorded_with_unknown_usage() -> None:
    provider = FakeProvider()
    provider.delay = 0.1
    config = settings().model_copy(update={"ai_timeout_seconds": 0.01})
    with TestClient(
        create_app(config, ai_provider=provider),
        base_url="http://localhost",
        client=("127.0.0.1", 12345),
    ) as client:
        player_id = seed(client)
        path = f"/api/players/{player_id}/diagnosis"
        assert client.post(path, json={}).status_code == 504
        state = client.get(path).json()
        assert state["latest_execution"]["error_code"] == "ai_timeout"
        assert state["latest_execution"]["usage"]["total_tokens"] is None


def test_unknown_evidence_and_external_urls_are_rejected() -> None:
    provider = DemoMatchProvider()
    config = settings()
    dashboard = build_dashboard(
        provider.players[0], provider.matches["demo-luna"], datetime.now(UTC), 20, None, None, 1100
    )
    context = build_context(dashboard, DiagnosisQuery(), config)
    payload = valid_payload()
    payload["strengths"][0]["evidence_ids"] = ["invented.round_economy"]
    with pytest.raises(AppError, match="ai_invalid_evidence"):
        validate_diagnosis(json.dumps(payload), context.evidence)
    payload = valid_payload()
    payload["summary"] = "Confira https://invented.example"
    with pytest.raises(AppError, match="ai_invalid_evidence"):
        validate_diagnosis(json.dumps(payload), context.evidence)


def test_confidence_is_capped_by_referenced_sample_size() -> None:
    provider = DemoMatchProvider()
    config = settings()
    dashboard = build_dashboard(
        provider.players[0], provider.matches["demo-luna"], datetime.now(UTC), 20, None, None, 1100
    )
    context = build_context(dashboard, DiagnosisQuery(), config)
    payload = valid_payload()
    payload["strengths"][0].update({"evidence_ids": ["recent.0"], "confidence": "strong"})
    assert (
        validate_diagnosis(json.dumps(payload), context.evidence).strengths[0].confidence
        == "limited"
    )


def test_context_limit_and_context_hash_are_deterministic() -> None:
    provider = DemoMatchProvider()
    config = settings()
    dashboard = build_dashboard(
        provider.players[0], provider.matches["demo-luna"], datetime.now(UTC), 20, None, None, 1100
    )
    first = build_context(dashboard, DiagnosisQuery(), config)
    assert first.fingerprint == build_context(dashboard, DiagnosisQuery(), config).fingerprint
    changed = config.model_copy(update={"gemini_chat_model": "gemini-different-test"})
    assert first.fingerprint != build_context(dashboard, DiagnosisQuery(), changed).fingerprint
    with pytest.raises(AppError, match="ai_context_too_large"):
        build_context(
            dashboard, DiagnosisQuery(), config.model_copy(update={"ai_max_context_chars": 2000})
        )


@pytest.mark.parametrize(
    "host,client_host,origin",
    [
        ("localhost", "203.0.113.10", None),
        ("untrusted.example", "127.0.0.1", None),
        ("localhost", "127.0.0.1", "https://untrusted.example"),
    ],
)
def test_generation_guards_prevent_untrusted_calls(
    host: str, client_host: str, origin: str | None
) -> None:
    provider = FakeProvider()
    with TestClient(
        create_app(settings(), ai_provider=provider),
        base_url=f"http://{host}",
        client=(client_host, 12345),
    ) as client:
        player_id = seed(client)
        result = client.post(
            f"/api/players/{player_id}/diagnosis",
            json={},
            headers={"Origin": origin} if origin else {},
        )
        assert result.status_code == 403
    assert provider.calls == []


def test_small_context_budget_does_not_hide_a_saved_valid_report(
    ai_client: tuple[TestClient, FakeProvider, str],
) -> None:
    client, provider, player_id = ai_client
    path = f"/api/players/{player_id}/diagnosis"
    previous = client.post(path, json={}).json()["report"]["id"]
    client.app.state.settings.ai_max_context_chars = 2000
    state = client.get(path).json()
    assert state["report"]["id"] == previous
    assert state["stale"] is True
    assert client.post(path, json={"refresh": True}).status_code == 422
    assert len(provider.calls) == 1
