from uuid import UUID

from fastapi.testclient import TestClient


def test_health_is_available_without_external_services(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "AloTactics API",
        "version": "0.1.0",
        "environment": "test",
        "data_provider": "demo",
        "phase": 5,
    }
    assert response.headers["cache-control"] == "no-store"
    assert UUID(response.headers["x-request-id"]).version == 4


def test_requests_receive_distinct_server_generated_ids(client: TestClient) -> None:
    first = client.get("/health", headers={"X-Request-ID": "untrusted-caller-value"})
    second = client.get("/health")

    assert first.headers["x-request-id"] != "untrusted-caller-value"
    assert first.headers["x-request-id"] != second.headers["x-request-id"]


def test_openapi_describes_the_health_contract(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["paths"]["/health"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]["$ref"].endswith("/HealthResponse")
