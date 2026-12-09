from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from scripts.prepare_public_demo import prepare
from sqlalchemy import func, select
from test_coach import FakeCoach, send
from test_diagnosis import seed, settings

from app.core.config import Settings
from app.infrastructure.database import Database
from app.main import create_app
from app.modules.activity.repository import budget
from app.modules.activity.schemas import EvaluationRun, EvaluationSuite
from app.modules.demo.service import assert_public_database
from app.modules.generation.models import AIExecutionRow
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.players.models import PlayerRow


def test_lab_real_records_privacy_filters_and_no_extra_calls() -> None:
    provider = FakeCoach()
    with TestClient(
        create_app(settings(), coach_provider=provider),
        base_url="http://localhost",
        client=("127.0.0.1", 1234),
    ) as client:
        player = seed(client)
        root = f"/api/players/{player}/conversations"
        conversation = client.post(root, json={}).json()
        turn = send(client, f"{root}/{conversation['id']}", "private-free-text-for-test")
        assert turn["status"] == "success"
        lab = client.get("/api/lab").json()
        assert lab["generation_budget"]["reserved"] == 2
        assert lab["session_budget"]["reserved"] == 2
        assert lab["total_executions"] == 2
        assert lab["executions"][0]["usage"]["total_tokens"] is None
        assert lab["turns"][0]["tools"] == ["get_performance_summary"]
        assert "private-free-text-for-test" not in client.get("/api/lab").text
        assert "unit-test-secret" not in client.get("/api/lab").text
        assert len(provider.calls) == 2
        assert len(client.get("/api/lab?limit=1").json()["executions"]) == 1
        assert client.get("/api/lab?kind=embedding").json()["total_executions"] == 0
        assert client.get("/api/lab?status=failed").json()["total_executions"] == 0
        assert client.get("/api/lab", headers={"Host": "public.example"}).status_code == 403
        assert client.get("/api/lab", headers={"Origin": "https://evil.example"}).status_code == 403
        assert client.get("/api/lab", headers={"X-Session-ID": "not-a-uuid"}).status_code == 422


def test_session_and_global_quota_are_both_enforced_and_restart_persistent(tmp_path: Path) -> None:
    config = settings()
    config.database_url = SecretStr(f"sqlite+pysqlite:///{(tmp_path / 'sessions.db').as_posix()}")
    config.ai_session_max_calls_per_24h = 2
    provider = FakeCoach()
    application = create_app(config, coach_provider=provider)
    session = str(uuid4())
    options = {"base_url": "http://localhost", "client": ("127.0.0.1", 1)}
    with TestClient(application, **options) as client:
        player = seed(client)
        root = f"/api/players/{player}/conversations"
        conversation = client.post(root, json={}).json()
        path = f"{root}/{conversation['id']}/messages"
        body = {"request_id": str(uuid4()), "message": "Revisar amostra"}
        assert (
            client.post(path, json=body, headers={"X-Session-ID": session}).json()["status"]
            == "success"
        )
        blocked = client.post(
            path, json={**body, "request_id": str(uuid4())}, headers={"X-Session-ID": session}
        ).json()
        assert blocked["error_code"] == "ai_session_budget"
        assert (
            client.post(path, json=body, headers={"X-Session-ID": session}).json()["status"]
            == "success"
        )
        assert len(provider.calls) == 2
    with TestClient(create_app(config), **options) as client:
        current = client.get("/api/lab", headers={"X-Session-ID": session}).json()
        assert current["session_budget"]["remaining"] == 0
        assert (
            client.get("/api/lab", headers={"X-Session-ID": str(uuid4())}).json()["session_budget"][
                "remaining"
            ]
            == 2
        )
        assert client.get("/api/lab").json()["generation_budget"]["reserved"] == 2


def test_moving_budget_release_time_and_expired_reservations() -> None:
    now = datetime.now(UTC)
    times = [(now - timedelta(hours=h)).timestamp() for h in (25, 23, 22, 21)]
    result = budget(times, 2)
    assert result.reserved == 3 and result.remaining == 0
    assert result.next_available_at is not None
    assert abs((result.next_available_at - (now + timedelta(hours=2))).total_seconds()) < 2


def test_larger_local_quotas_preserve_prior_reservations_and_enforce_both_caps() -> None:
    config = settings(ai_max_calls_per_24h=1000, ai_session_max_calls_per_24h=500)
    provider = FakeCoach()
    app = create_app(config, coach_provider=provider)
    browser_session = str(uuid4())
    headers = {"X-Session-ID": browser_session}
    digest = sha256(f"alotactics-session:{browser_session}".encode()).hexdigest()
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)

        def reserve_owned_fixtures(count: int, session_hash: str) -> None:
            now = datetime.now(UTC)
            rows = []
            for _ in range(count):
                execution = AIExecution(
                    id=str(uuid4()),
                    requested_model="owned-test-model",
                    actual_model=None,
                    prompt_id="owned-quota-fixture",
                    prompt_version="fixture",
                    status="failed",
                    error_code="owned-test-failure",
                    created_at=now,
                    latency_ms=0,
                    context_chars=0,
                    usage=TokenUsage(),
                    finish_reason=None,
                )
                rows.append(
                    AIExecutionRow(
                        id=execution.id,
                        player_id=player,
                        created_at=now.timestamp(),
                        blocked_until=0,
                        session_hash=session_hash,
                        payload=execution.model_dump(mode="json"),
                    )
                )
            with app.state.database.sessions.begin() as session:
                session.add_all(rows)

        reserve_owned_fixtures(100, digest)
        conversation = client.post(f"/api/players/{player}/conversations", json={}).json()
        path = f"/api/players/{player}/conversations/{conversation['id']}/messages"

        def question():
            return client.post(
                path,
                json={
                    "request_id": str(uuid4()),
                    "message": "Revisar amostra",
                },
                headers=headers,
            ).json()

        assert question()["status"] == "success"
        usage = client.get("/api/lab", headers=headers).json()
        assert usage["session_budget"]["reserved"] == 102
        assert usage["session_budget"]["remaining"] == 398
        assert usage["generation_budget"]["remaining"] == 898
        reserve_owned_fixtures(398, digest)
        assert question()["error_code"] == "ai_session_budget"
        reserve_owned_fixtures(500, "owned-other-session")
        assert question()["error_code"] == "ai_budget_exhausted"
        assert len(provider.calls) == 2


def test_request_body_limit_cors_and_chunked_body() -> None:
    with TestClient(
        create_app(
            Settings(_env_file=None, app_env="test", database_url="sqlite+pysqlite:///:memory:")
        )
    ) as client:
        response = client.post(
            "/api/players/sync",
            content=iter([b"x" * 20000, b"y" * 20000]),
            headers={"Origin": "http://localhost:3000", "Content-Type": "application/json"},
        )
        assert response.status_code == 413
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert "xxxx" not in response.text
        assert client.get("/health").status_code == 200


def test_evaluation_only_appears_after_real_persisted_run() -> None:
    application = create_app(settings())
    with TestClient(application, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        assert client.get("/api/lab").json()["evaluation"] is None
        run = EvaluationRun(
            id=str(uuid4()),
            created_at=datetime.now(UTC),
            suites=[
                EvaluationSuite(
                    name="unit-test-controlled",
                    mode="test",
                    passed=0,
                    total=1,
                    cases=[{"id": "intentional-failure", "passed": False}],
                    limitation="Controlled test, not a model benchmark",
                )
            ],
        )
        application.state.lab_repository.save_evaluation(run)
        recorded = client.get("/api/lab").json()["evaluation"]
        assert recorded["suites"][0]["passed"] == 0
        assert recorded["suites"][0]["cases"][0]["passed"] is False


def production(path: Path) -> Settings:
    return Settings(
        _env_file=None,
        app_env="production",
        database_url=f"sqlite+pysqlite:///{path.as_posix()}",
        cors_origins=["https://demo.example"],
    )


def test_public_demo_is_fixture_only_read_only_and_has_no_live_ai(tmp_path: Path) -> None:
    path = tmp_path / "public.db"
    prepare(path)
    provider = FakeCoach()
    app = create_app(production(path), coach_provider=provider)
    with TestClient(app, base_url="https://demo.example", client=("203.0.113.2", 1)) as client:
        assert client.get("/api/config").json()["mode"] == "public_demo"
        players = client.get("/api/players").json()
        assert len(players) == 2 and all(p["source"] == "demo" for p in players)
        assert client.get("/api/players/demo-luna/dashboard").status_code == 200
        for _ in range(2):
            response = client.post(
                "/api/players/sync",
                json={
                    "provider": "demo",
                    "game_name": "Luna Estratégica",
                    "tag_line": "DEMO",
                    "limit": 20,
                },
            )
            assert response.status_code == 200 and response.json()["cached"]
        assert (
            client.post(
                "/api/players/sync",
                json={"provider": "demo", "game_name": "invented", "tag_line": "DEMO"},
            ).status_code
            == 404
        )
        assert client.get("/api/lab").status_code == 403
        assert client.get("/api/players?source=riot").status_code == 403
        assert client.post("/api/players/demo-luna/diagnosis", json={}).status_code == 403
        assert client.get("/api/players/demo-luna/conversations").status_code == 403
        assert client.post("/api/knowledge/index").status_code == 403
        assert (
            client.post("/api/knowledge/search", json={"query": "Testar busca"}).status_code == 403
        )
        example = client.get("/api/demo/coach-example").json()
        assert example["citations"] and len(example["calls"]) == 2
        assert "gravado" in example["label"]
        assert provider.calls == []
        with app.state.database.sessions() as session:
            assert session.scalar(select(func.count()).select_from(PlayerRow)) == 2
            assert session.scalar(select(func.count()).select_from(AIExecutionRow)) == 0


def test_public_startup_refuses_private_activity_and_existing_prepare_target(
    tmp_path: Path,
) -> None:
    path = tmp_path / "public.db"
    prepare(path)
    with pytest.raises(ValueError):
        prepare(path)
    db = Database(f"sqlite+pysqlite:///{path.as_posix()}")
    with db.sessions.begin() as session:
        row = session.get(PlayerRow, "demo-luna")
        assert row is not None
        row.source = "riot"
    with pytest.raises(ValueError):
        assert_public_database(db, frozenset({"demo-luna", "demo-caio"}))
    db.close()


@pytest.mark.parametrize(
    "values",
    [
        {"enable_ai_generation": True},
        {"enable_knowledge_embeddings": True},
        {"riot_api_key": "secret"},
        {"gemini_api_key": "secret"},
    ],
)
def test_production_rejects_provider_credentials_or_live_flags(values: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="sqlite+pysqlite:///:memory:",
            **values,
        )
