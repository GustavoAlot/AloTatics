import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_allowed_browser_origin_can_read_health(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "X-Request-ID" in response.headers["access-control-expose-headers"]
    assert "access-control-allow-credentials" not in response.headers


def test_unlisted_origin_has_no_cors_grant(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": "https://untrusted.example"})

    assert "access-control-allow-origin" not in response.headers


def test_preflight_allows_health_get(client: TestClient) -> None:
    response = client.options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-methods"] == "GET, POST"


def test_missing_resource_returns_consistent_error(client: TestClient) -> None:
    response = client.get("/not-a-route")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_error"
    assert response.json()["error"]["request_id"] == response.headers["x-request-id"]


def test_internal_errors_do_not_leak_secrets_in_response_or_app_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    application = create_app(
        Settings(
            _env_file=None,
            app_env="test",
            database_url="sqlite+pysqlite:///:memory:",
        )
    )

    @application.get("/test-failure")
    def fail() -> None:
        raise RuntimeError("private-provider-secret")

    with TestClient(application) as client, caplog.at_level(logging.INFO, logger="alotactics.api"):
        response = client.get(
            "/test-failure?key=private-query-secret",
            headers={"Origin": "http://localhost:3000", "Authorization": "private-header-secret"},
        )

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    app_logs = " ".join(
        record.message for record in caplog.records if record.name == "alotactics.api"
    )
    for secret in ["private-provider-secret", "private-query-secret", "private-header-secret"]:
        assert secret not in response.text
        assert secret not in app_logs


def test_validation_error_does_not_echo_untrusted_input() -> None:
    application = create_app(
        Settings(
            _env_file=None,
            app_env="test",
            database_url="sqlite+pysqlite:///:memory:",
        )
    )

    @application.get("/test-input")
    def number(value: int) -> dict[str, int]:
        return {"value": value}

    with TestClient(application) as client:
        response = client.get("/test-input?value=private-input-secret")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert "private-input-secret" not in response.text
