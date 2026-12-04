import asyncio
from collections.abc import Callable
from datetime import UTC, datetime

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import AppError
from app.core.http import retry_seconds
from app.main import create_app
from app.modules.players.providers.normalize import normalize_match
from app.modules.players.providers.riot import RiotClient


def raw_match(
    match_id: str = "BR1_123", placement: int = 2, queue: int = 1100
) -> dict[str, object]:
    return {
        "metadata": {"match_id": match_id, "participants": ["test-puuid"]},
        "info": {
            "game_datetime": 1734000000000,
            "game_length": 2100.0,
            "game_version": "Version 14.24.1 (Dec 12 2024)",
            "tft_set_number": 13,
            "queue_id": queue,
            "tft_game_type": "standard",
            "participants": [
                {
                    "puuid": "test-puuid",
                    "placement": placement,
                    "level": 8,
                    "time_eliminated": 2000.0,
                    "traits": [
                        {"name": "TFT13_Rebel", "num_units": 7, "tier_current": 2, "style": 2}
                    ],
                    "units": [
                        {
                            "character_id": "TFT13_Zoe",
                            "tier": 2,
                            "rarity": 3,
                            "items": [12],
                            "itemNames": ["TFT_Item_JeweledGauntlet"],
                        }
                    ],
                }
            ],
        },
    }


def riot_settings(**overrides: object) -> Settings:
    return Settings.model_validate(
        {
            "app_env": "test",
            "enable_riot_integration": True,
            "riot_api_key": SecretStr("test-key-only"),
            "riot_request_interval_seconds": 0,
            "database_url": SecretStr("sqlite+pysqlite:///:memory:"),
            **overrides,
        }
    )


def run_client(
    handler: Callable[[httpx.Request], httpx.Response],
) -> tuple[RiotClient, list[float]]:
    waits: list[float] = []

    async def sleep(seconds: float) -> None:
        waits.append(seconds)

    return RiotClient(riot_settings(), transport=httpx.MockTransport(handler), sleep=sleep), waits


@pytest.mark.parametrize(
    "status,code,attempts",
    [
        (401, "riot_key_rejected", 1),
        (403, "riot_key_rejected", 1),
        (404, "riot_not_found", 1),
        (429, "riot_rate_limited", 1),
        (500, "riot_unavailable", 3),
        (502, "riot_unavailable", 3),
        (503, "riot_unavailable", 3),
        (504, "riot_unavailable", 3),
    ],
)
def test_upstream_failures_are_safe_and_retries_are_bounded(
    status: int, code: str, attempts: int
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            status,
            headers={"Retry-After": "12"} if status == 429 else {},
            json={"private": "must-not-appear"},
        )

    client, _ = run_client(handler)

    async def check() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await client.get("/riot/account/v1/accounts/by-riot-id/Test/BR1")
            assert captured.value.code == code
            assert "must-not-appear" not in captured.value.message
            assert "test-key-only" not in captured.value.message
            assert len(requests) == attempts
            assert requests[0].headers["X-Riot-Token"] == "test-key-only"
            assert "test-key-only" not in str(requests[0].url)
            assert all(r.url.host == "americas.api.riotgames.com" for r in requests)
        finally:
            await client.close()

    asyncio.run(check())


def test_retry_after_blocks_subsequent_requests_without_sleeping_or_hammering() -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(429, headers={"Retry-After": "60"})

    client, _ = run_client(handler)

    async def check() -> None:
        try:
            for _ in range(2):
                with pytest.raises(AppError) as captured:
                    await client.get("/test")
                assert captured.value.retry_after is not None
                assert captured.value.retry_after >= 59
            assert len(requests) == 1
        finally:
            await client.close()

    asyncio.run(check())


def test_timeout_retries_then_reports_safe_error() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("private-url-or-key", request=request)

    client, _ = run_client(handler)

    async def check() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await client.get("/test")
            assert captured.value.code == "riot_timeout"
            assert "private-url-or-key" not in captured.value.message
            assert attempts == 3
        finally:
            await client.close()

    asyncio.run(check())


def test_rate_headers_apply_shared_cooldown() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200,
            json={},
            headers={"X-App-Rate-Limit": "100:120", "X-App-Rate-Limit-Count": "100:120"},
        )

    client, _ = run_client(handler)

    async def check() -> None:
        try:
            await client.get("/first")
            with pytest.raises(AppError) as captured:
                await client.get("/second")
            assert captured.value.code == "riot_rate_limited"
            assert len(calls) == 1
        finally:
            await client.close()

    asyncio.run(check())


def test_missing_key_and_invalid_json_are_explicit() -> None:
    client = RiotClient(riot_settings(riot_api_key=SecretStr("")))

    async def missing() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await client.get("/test")
            assert captured.value.code == "riot_key_missing"
        finally:
            await client.close()

    asyncio.run(missing())

    invalid, _ = run_client(lambda _: httpx.Response(200, text="not-json"))

    async def malformed() -> None:
        try:
            with pytest.raises(AppError) as captured:
                await invalid.get("/test")
            assert captured.value.code == "riot_invalid_response"
        finally:
            await invalid.close()

    asyncio.run(malformed())


def test_normalization_preserves_observations_and_handles_legacy_queue_field() -> None:
    data = raw_match()
    normalized = normalize_match(data, "test-puuid", "BR1_123")
    assert normalized.patch == "14.24"
    assert normalized.placement == 2
    assert normalized.played_at.tzinfo == UTC
    assert normalized.units[0].rarity == 3  # not interpreted as champion cost
    assert normalized.units[0].item_names == ["TFT_Item_JeweledGauntlet"]
    assert normalized.survival_seconds == 2000
    assert "gold_spent" not in normalized.model_dump()
    info = data["info"]
    info["queueId"] = info.pop("queue_id")
    assert normalize_match(data, "test-puuid", "BR1_123").queue_id == 1100


@pytest.mark.parametrize(
    "payload,puuid,expected",
    [
        ({}, "test-puuid", "BR1_123"),
        (raw_match(), "not-in-lobby", "BR1_123"),
        (raw_match(), "test-puuid", "BR1_wrong"),
        (raw_match(placement=0), "test-puuid", "BR1_123"),
    ],
)
def test_invalid_match_contracts_never_become_fake_data(
    payload: object, puuid: str, expected: str
) -> None:
    with pytest.raises(AppError) as captured:
        normalize_match(payload, puuid, expected)
    assert captured.value.code == "riot_invalid_response"


def test_private_riot_flow_uses_official_routes_and_cached_snapshots() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if "/accounts/by-riot-id/" in request.url.path:
            return httpx.Response(
                200, json={"puuid": "test-puuid", "gameName": "Test", "tagLine": "BR1"}
            )
        if request.url.path.endswith("/ids"):
            assert request.url.host == "americas.api.riotgames.com"
            assert request.url.params["count"] == "10"
            return httpx.Response(200, json=["BR1_123", "BR1_124", "BR1_123"])
        if "/tft/league/v1/by-puuid/" in request.url.path:
            assert request.url.host == "br1.api.riotgames.com"
            return httpx.Response(
                200,
                json=[
                    {"queueType": "RANKED_TFT", "tier": "GOLD", "rank": "II", "leaguePoints": 30}
                ],
            )
        return httpx.Response(200, json=raw_match(request.url.path.rsplit("/", 1)[1]))

    application = create_app(riot_settings(), riot_transport=httpx.MockTransport(handler))
    with TestClient(
        application, base_url="http://localhost", client=("127.0.0.1", 12345)
    ) as client:
        body = {"provider": "riot", "game_name": "Test", "tag_line": "BR1", "limit": 10}
        first = client.post("/api/players/sync", json=body)
        assert first.status_code == 200, first.text
        assert first.json()["new_matches"] == 2
        assert len(requests) == 5
        second = client.post("/api/players/sync", json=body)
        assert second.json()["cached"] is True
        assert len(requests) == 5
        player = first.json()["player"]
        dashboard = client.get(f"/api/players/{player['id']}/dashboard")
        assert dashboard.json()["player"]["source"] == "riot"
        assert dashboard.json()["metrics"]["match_count"] == 2
        assert dashboard.json()["player"]["rank"] == "Ouro II · 30 PDL"
        assert "test-puuid" not in dashboard.text
        assert "test-key-only" not in client.get("/api/config").text


def test_riot_guard_rejects_remote_clients_and_rebinding_hosts() -> None:
    application = create_app(riot_settings())
    body = {"provider": "riot", "game_name": "Test", "tag_line": "BR1"}
    with TestClient(
        application, base_url="http://localhost", client=("203.0.113.1", 12345)
    ) as client:
        assert client.post("/api/players/sync", json=body).status_code == 403
    application = create_app(riot_settings())
    with TestClient(
        application, base_url="http://evil.example", client=("127.0.0.1", 12345)
    ) as client:
        assert client.post("/api/players/sync", json=body).status_code == 403


def test_retry_after_accepts_seconds_dates_and_malformed_fallback() -> None:
    assert retry_seconds("2.2") == 3
    assert retry_seconds("NaN") == 30
    assert retry_seconds("invalid") == 30
    assert retry_seconds(None) == 30
    assert retry_seconds(datetime(2030, 1, 1, tzinfo=UTC).strftime("%a, %d %b %Y %H:%M:%S GMT")) > 1
