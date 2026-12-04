from fastapi.testclient import TestClient


def sync_demo(client: TestClient, limit: int = 20, index: int = 0) -> dict[str, object]:
    profile = client.get("/api/config").json()["demo_players"][index]
    response = client.post(
        "/api/players/sync",
        json={
            "provider": "demo",
            "game_name": profile["game_name"],
            "tag_line": profile["tag_line"],
            "region": "BR1",
            "limit": limit,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_demo_sync_dashboard_and_match_detail(client: TestClient) -> None:
    result = sync_demo(client)
    assert result["new_matches"] == 20
    assert result["cached"] is False
    profile = result["player"]
    assert profile["source"] == "demo"
    assert "puuid" not in profile
    response = client.get(f"/api/players/{profile['id']}/dashboard")
    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard["metrics"]["match_count"] == 20
    placements = [match["placement"] for match in dashboard["matches"]]
    assert dashboard["metrics"]["average_placement"] == round(sum(placements) / 20, 2)
    assert sum(dashboard["distribution"]) == 20
    assert len(dashboard["compositions"]) >= 3
    assert len(dashboard["patches"]) == 2
    first = dashboard["matches"][0]
    detail = client.get(f"/api/players/{profile['id']}/matches/{first['id']}")
    assert detail.json() == first
    assert any("fictícios" in text for text in dashboard["limitations"])


def test_sync_is_cached_and_incremental_without_duplicate_rows(client: TestClient) -> None:
    first = sync_demo(client, limit=10)
    cached = sync_demo(client, limit=10)
    expanded = sync_demo(client, limit=20)
    assert first["new_matches"] == 10
    assert cached["new_matches"] == 0
    assert cached["cached"] is True
    assert expanded["new_matches"] == 10
    assert expanded["total_matches"] == 20
    assert len(client.get("/api/players").json()) == 1


def test_history_filters_and_period_samples(client: TestClient) -> None:
    result = sync_demo(client, limit=50, index=1)
    player = result["player"]
    path = f"/api/players/{player['id']}/dashboard"
    summary = client.get(path, params={"limit": 20}).json()
    assert summary["comparison"]["recent"]["match_count"] == 20
    assert summary["comparison"]["previous"]["match_count"] == 20
    filtered = client.get(path, params={"limit": 50, "patch": "14.23"}).json()
    assert filtered["metrics"]["match_count"] == 25
    assert all(match["patch"] == "14.23" for match in filtered["matches"])
    empty = client.get(path, params={"queue_id": 1090}).json()
    assert empty["metrics"]["match_count"] == 0
    assert empty["metrics"]["average_placement"] is None
    assert empty["comparison"]["average_placement_delta"] is None
    assert client.get(path, params={"limit": 1000}).status_code == 422


def test_simulated_and_real_sources_cannot_be_substituted(client: TestClient) -> None:
    sync_demo(client)
    response = client.post(
        "/api/players/sync",
        json={
            "provider": "riot",
            "game_name": "Luna Estratégica",
            "tag_line": "DEMO",
            "limit": 20,
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "riot_private_only"
    assert client.get("/api/players?source=riot").status_code == 403


def test_foreign_origin_cannot_trigger_a_sync(client: TestClient) -> None:
    response = client.post(
        "/api/players/sync",
        headers={"Origin": "https://untrusted.example"},
        json={
            "provider": "demo",
            "game_name": "Luna Estratégica",
            "tag_line": "DEMO",
            "limit": 20,
        },
    )
    assert response.status_code == 403
    assert client.get("/api/players").json() == []


def test_match_ownership_is_checked(client: TestClient) -> None:
    first, second = sync_demo(client), sync_demo(client, index=1)
    profile1, profile2 = first["player"], second["player"]
    match = client.get(f"/api/players/{profile1['id']}/dashboard").json()["matches"][0]
    assert client.get(f"/api/players/{profile2['id']}/matches/{match['id']}").status_code == 404
