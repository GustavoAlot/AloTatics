"""Independent small samples exercise privacy, outcome denominators and atomic acquisition."""

import asyncio
import json
from collections.abc import Iterator
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from test_coach import FakeCoach, final, function, send
from test_diagnosis import seed, settings
from test_riot import raw_match, riot_settings

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.infrastructure.database import Database, migrate
from app.main import create_app
from app.modules.analytics.patterns import PatternService, patterns
from app.modules.analytics.service import build_dashboard
from app.modules.demo.service import assert_public_database
from app.modules.players.catalog import unit_reference
from app.modules.players.models import CollectedLobbyRow, MatchRow, RankObservationRow
from app.modules.players.observations import ObservationRepository, lobby_key
from app.modules.players.providers.normalize import normalize_acquisition
from app.modules.players.schemas import (
    Match,
    MatchAcquisition,
    Player,
    RankObservation,
    ResolvedPlayer,
)


def full_lobby(match_id: str = "BR1_123", queue: int = 1100) -> dict[str, Any]:
    raw: dict[str, Any] = deepcopy(raw_match(match_id, queue=queue))
    template = raw["info"]["participants"][0]
    raw["info"]["participants"] = [
        dict(
            deepcopy(template),
            puuid=f"private-puuid-{i}",
            riotIdGameName=f"private-name-{i}",
            riotIdTagline="private-tag",
            placement=i,
            gold_left=0 if i == 2 else i * 10,
            last_round=30,
            players_eliminated=0,
            total_damage_to_players=90,
            arbitrary_sensitive_field="discard-this",
        )
        for i in range(1, 9)
    ]
    return raw


def acquisition(match_id: str = "BR1_123") -> MatchAcquisition:
    return normalize_acquisition(full_lobby(match_id), "private-puuid-2", match_id)


def resolved(identifier: str = "test-owner", rank: bool = False) -> ResolvedPlayer:
    return ResolvedPlayer(
        profile=Player(id=identifier, game_name="Private Owner", tag_line="BR1", source="riot"),
        puuid="private-puuid-2",
        rank_observation=RankObservation(
            observed_at=datetime.now(UTC),
            label="Ouro II · 10 PDL",
            tier="GOLD",
            division="II",
            league_points=10,
        )
        if rank
        else None,
    )


@pytest.fixture
def database() -> Iterator[Database]:
    db = Database("sqlite+pysqlite:///:memory:")
    migrate(db.engine)
    yield db
    db.close()


def test_sanitized_complete_lobby_discards_all_opponent_identifiers() -> None:
    result = acquisition()
    assert result.lobby is not None
    assert len(result.lobby.boards) == 8
    serialized = result.lobby.model_dump_json()
    for sensitive in ("puuid", "private-name", "riotId", "private-tag", "discard-this", "BR1_123"):
        assert sensitive not in serialized
    assert result.match.final_stats is not None
    assert result.match.final_stats.gold_left == 0
    assert result.match.final_stats.damage_to_players == 90


@pytest.mark.parametrize("queue", [1090, 1100, 1160, 1130])
def test_only_complete_standard_lobbies_are_collected(queue: int) -> None:
    result = normalize_acquisition(full_lobby(queue=queue), "private-puuid-2", "BR1_123")
    assert (result.lobby is not None) == (queue in {1090, 1100})
    partial = normalize_acquisition(raw_match(), "test-puuid", "BR1_123")
    assert partial.lobby is None


def test_invalid_opponent_board_returns_safe_provider_error() -> None:
    raw = full_lobby()
    raw["info"]["participants"][0]["level"] = -1
    with pytest.raises(AppError) as error:
        normalize_acquisition(raw, "private-puuid-2", "BR1_123")
    assert error.value.code == "riot_invalid_response"
    assert "private" not in error.value.message


def test_original_snapshot_hash_is_stable_and_lobby_dedup_spans_profiles(
    database: Database,
) -> None:
    from app.modules.players.repository import MatchRepository

    repository = MatchRepository(database)
    fetched = acquisition()
    legacy = fetched.match.model_dump(mode="json")
    legacy.pop("final_stats")
    original = Match.model_validate(legacy)
    assert original.model_dump(mode="json") == legacy
    repository.save(resolved(), [original], 10)
    with database.sessions() as session:
        row = session.get(MatchRow, ("test-owner", "BR1_123"))
        assert row is not None
        old_hash = row.snapshot_hash
    repository.save(resolved(rank=True), [fetched.match], 10, [fetched])
    repository.save(resolved("second-owner"), [fetched.match], 10, [fetched])
    with database.sessions() as session:
        assert session.scalar(select(func.count()).select_from(CollectedLobbyRow)) == 1
        assert session.scalar(select(func.count()).select_from(RankObservationRow)) == 1
        row = session.get(MatchRow, ("test-owner", "BR1_123"))
        assert row is not None and row.snapshot_hash == old_hash == content_hash(legacy)
        assert row.payload == legacy
    assert ObservationRepository(database).known_keys("riot") == {lobby_key("riot", "BR1_123")}
    assert len(ObservationRepository(database).ranks("test-owner")) == 1


def test_new_observations_roll_back_with_failed_batch(database: Database) -> None:
    from app.modules.players.repository import MatchRepository

    def reject_rank(*arguments: Any) -> None:
        if str(arguments[2]).startswith("INSERT INTO rank_observations"):
            raise RuntimeError("injected failure")

    event.listen(database.engine, "before_cursor_execute", reject_rank)
    fetched = acquisition()
    with pytest.raises(RuntimeError):
        MatchRepository(database).save(resolved(rank=True), [fetched.match], 10, [fetched])
    event.remove(database.engine, "before_cursor_execute", reject_rank)
    assert MatchRepository(database).players("riot") == []
    with database.sessions() as session:
        assert session.scalar(select(func.count()).select_from(CollectedLobbyRow)) == 0


def test_retention_expiry_capacity_and_rank_limit(database: Database) -> None:
    from app.modules.players.repository import MatchRepository

    owner = resolved()
    MatchRepository(database).save(owner, [], 10)
    fetched = acquisition()
    assert fetched.lobby is not None
    now = datetime.now(UTC)
    with database.sessions.begin() as session:
        for index in range(1002):
            session.add(
                CollectedLobbyRow(
                    source_match_key=f"{index:064x}",
                    source="riot",
                    played_at=index,
                    acquired_at=(now - timedelta(days=31)).timestamp()
                    if index == 0
                    else now.timestamp() + index,
                    patch="14.24",
                    set_number=13,
                    queue_id=1100,
                    payload=fetched.lobby.model_dump(mode="json"),
                    snapshot_hash="a" * 64,
                    normalization_version="anonymous-final-board-v1",
                )
            )
        for index in range(202):
            rank = RankObservation(observed_at=now + timedelta(seconds=index), label="Ouro II")
            session.add(
                RankObservationRow(
                    id=str(index),
                    player_id=owner.profile.id,
                    observed_at=rank.observed_at.timestamp(),
                    payload=rank.model_dump(mode="json"),
                )
            )
    observation = ObservationRepository(database)
    assert len(observation.lobbies("riot", 13, 1100, "14.24")) == 500
    observation.prune()
    MatchRepository(database).save(owner, [], 10)
    with database.sessions() as session:
        assert session.scalar(select(func.count()).select_from(CollectedLobbyRow)) == 1000
        assert session.get(CollectedLobbyRow, "0" * 64) is None
    assert len(observation.ranks(owner.profile.id)) == 200


def test_build_metrics_use_one_outcome_per_board_and_preserve_item_multiplicity() -> None:
    base = acquisition().match
    unit = base.units[0]
    first = base.model_copy(
        deep=True,
        update={"id": "game-one", "placement": 1, "units": [unit, unit.model_copy(deep=True)]},
    )
    second = base.model_copy(deep=True, update={"id": "game-two", "placement": 8})
    result = patterns([first, first, second], "profile", "riot", "unit_builds")
    assert result.game_count == result.board_count == 2
    assert result.groups[0].metrics.model_dump() == dict(
        match_count=2, average_placement=4.5, top_four_rate=50.0, win_rate=50.0
    )
    assert result.groups[0].observation_count == 3
    two_items = second.model_copy(deep=True, update={"id": "two-items"})
    two_items.units[0].item_names *= 2
    stars = second.model_copy(deep=True, update={"id": "three-stars"})
    stars.units[0].tier = 3
    assert (
        len(patterns([first, second, two_items, stars], "profile", "riot", "unit_builds").groups)
        == 3
    )


def test_scope_unknown_patch_roster_and_final_field_missingness() -> None:
    base = acquisition().match
    variants = [
        base.model_copy(deep=True, update={"id": str(index), **change})
        for index, change in enumerate(
            [
                {},
                {"patch": "TFT Unreal Version ?.?.?.?"},
                {"queue_id": 1090},
                {"set_number": 19},
                {"final_stats": None},
            ]
        )
    ]
    report = patterns(variants, "profile", "riot", "unit_builds")
    assert len(report.groups) == 4
    assert any(not group.patch_known for group in report.groups)
    gold = report.final_fields[0]
    assert gold.average == 0 and gold.observed_count == 4 and gold.missing_count == 1
    altered = base.model_copy(deep=True, update={"id": "other-roster"})
    altered.units.append(base.units[0].model_copy(update={"character_id": "TFT13_Ekko"}))
    assert len(patterns([base, altered], "profile", "riot", "formations").groups) == 2


def test_corpus_source_set_queue_patch_filters_and_bounded_tool(database: Database) -> None:
    from app.modules.players.repository import MatchRepository

    fetched = acquisition()
    owner = resolved()
    MatchRepository(database).save(owner, [fetched.match], 10, [fetched])
    dash = build_dashboard(owner.profile, [fetched.match], datetime.now(UTC), 10, None, 13, 1100)
    service = PatternService(ObservationRepository(database))
    result = service.report(dash, "collected_lobbies", "levels", None)
    assert result.game_count == 1 and result.board_count == 8
    assert result.groups[0].metrics.average_placement == 4.5
    assert result.groups[0].metrics.top_four_rate == 50
    assert result.groups[0].metrics.win_rate == 12.5
    data = service.tool_report(dash, "collected_lobbies", "unit_builds", None)
    assert len(json.dumps(data, ensure_ascii=False)) < 7000
    assert "private" not in json.dumps(data)
    for source, number, queue, version in [
        ("demo", 13, 1100, None),
        ("riot", 19, 1100, None),
        ("riot", 13, 1090, None),
        ("riot", 13, 1100, "14.23"),
    ]:
        assert ObservationRepository(database).lobbies(source, number, queue, version) == []


def test_rank_and_lobby_activity_are_rejected_in_public_database(database: Database) -> None:
    from app.modules.players.providers.demo import DemoMatchProvider
    from app.modules.players.repository import MatchRepository

    demo = DemoMatchProvider()
    owner = ResolvedPlayer(
        profile=demo.players[0],
        puuid="demo-luna",
        rank_observation=RankObservation(observed_at=datetime.now(UTC), label="Test observation"),
    )
    MatchRepository(database).save(owner, [], 10)
    with pytest.raises(ValueError, match="private activity"):
        assert_public_database(database, frozenset([owner.profile.id]))


def test_official_reference_cost_is_explicit_patch_bound_and_markup_free() -> None:
    current = unit_reference(19, "16.23", "DA_Vladimir19")
    assert current is not None and current.cost == 5
    assert current.unlock_conditions
    assert all("<" not in text for text in current.unlock_conditions)
    legacy = unit_reference(13, "14.24", "TFT13_Vladimir")
    assert legacy is not None and legacy.cost is None
    assert unit_reference(19, "TFT Unreal Version ?.?.?.?", "DA_Vladimir19") is None
    assert unit_reference(18, "16.23", "DA_Vladimir19") is None


def test_existing_real_snapshot_backfills_lobby_without_rewriting_or_expanding_player_calls() -> (
    None
):
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requests.append(path)
        if "/accounts/" in path:
            return httpx.Response(200, json={"puuid": "private-puuid-2"})
        if "/league/" in path:
            return httpx.Response(
                200, json=[dict(queueType="RANKED_TFT", tier="GOLD", rank="II", leaguePoints=10)]
            )
        if path.endswith("/ids"):
            return httpx.Response(200, json=["BR1_123"])
        return httpx.Response(200, json=full_lobby())

    app = create_app(
        riot_settings(sync_cache_seconds=0), riot_transport=httpx.MockTransport(handler)
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        # Simulates the pre-upgrade selected-only snapshot without a lobby.
        from app.modules.players.providers.riot import RiotMatchProvider
        from app.modules.players.repository import MatchRepository

        provider = RiotMatchProvider(app.state.riot_client)
        owner = asyncio.run(provider.get_player("Name", "BR1", "BR1"))
        original = acquisition().match.model_copy(update={"final_stats": None})
        repository: MatchRepository = app.state.repository
        repository.save(owner, [original], 10)
        requests.clear()
        for _ in range(2):
            response = client.post(
                "/api/players/sync",
                json=dict(provider="riot", game_name="Name", tag_line="BR1", limit=10),
            )
            assert response.status_code == 200, response.text
        assert requests.count("/tft/match/v1/matches/BR1_123") == 1
        assert all(
            "private-puuid-1" not in path and "private-puuid-3" not in path for path in requests
        )
        assert repository.load(owner.profile.id)[1][0].final_stats is None
        endpoint = f"/api/players/{owner.profile.id}"
        assert (
            client.get(endpoint + "/patterns?population=collected_lobbies").json()["board_count"]
            == 8
        )
        history = client.get(endpoint + "/rank-history").json()
        assert history[0]["league_points"] == 10


def test_patterns_native_tool_uses_single_dashboard_scope_and_private_digest() -> None:
    fake = FakeCoach([[function("get_observed_patterns", {"view": "unit_builds"})], [final()]])
    app = create_app(settings(), coach_provider=fake)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)
        root = f"/api/players/{player}/conversations"
        conversation = client.post(root, json={}).json()
        with patch.object(
            app.state.coach_service, "snapshot", wraps=app.state.coach_service.snapshot
        ) as snapshot:
            turn = send(client, f"{root}/{conversation['id']}", "Quais itens observei?")
        assert snapshot.call_count == 1
        assert turn["status"] == "success", turn
        tool = turn["tool_executions"][0]
        assert tool["source_snapshot_hash"]
        assert tool["result"]["data"]["population"] == "profile"
        contents = json.dumps([content.model_dump(mode="json") for content in fake.calls[1][0]])
        for private in ("reference_hash", "source_snapshot_hash", "demo-luna", "DEMO_LUNA", "Luna"):
            assert private not in contents


def test_pattern_and_rank_routes_reject_nonlocal_requests() -> None:
    app = create_app(settings())
    with TestClient(app) as client:
        for suffix in ("patterns", "rank-history"):
            assert client.get(f"/api/players/unknown/{suffix}").status_code == 403


@pytest.mark.parametrize(
    "arguments",
    [
        {"player_id": "other-player"},
        {"set_number": 19},
        {"patch": "other"},
        {"population": "global_meta"},
        {"character_id": "x" * 101},
    ],
)
def test_pattern_tool_rejects_injected_scope_and_unsupported_arguments(
    arguments: dict[str, Any],
) -> None:
    from app.modules.coach.tools import execute_tool
    from app.modules.players.providers.demo import DemoMatchProvider

    demo = DemoMatchProvider()
    dash = build_dashboard(
        demo.players[0], demo.matches["demo-luna"], datetime.now(UTC), 20, None, 13, 1100
    )
    result = asyncio.run(execute_tool("get_observed_patterns", arguments, dash, "tool.1", 3))
    assert result.error_code == "tool_invalid_arguments"


def test_empty_local_corpus_cannot_support_a_grounded_answer() -> None:
    provider = FakeCoach(
        [
            [function("get_observed_patterns", {"population": "collected_lobbies"})],
            [final(evidence_status="insufficient", evidence_ids=[])],
        ]
    )
    app = create_app(settings(), coach_provider=provider)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)
        root = f"/api/players/{player}/conversations"
        created = client.post(root, json={}).json()
        turn = send(client, f"{root}/{created['id']}", "Compare com os lobbies")
        assert turn["status"] == "success", turn
        assert turn["answer"]["evidence_status"] == "insufficient"
        terminal = next(d for d in provider.schemas[1] if d["name"] == "finish_coaching")
        assert terminal["parameters_json_schema"]["properties"]["evidence_ids"]["maxItems"] == 0


def test_repeated_sync_does_not_refetch_known_nonstandard_games_for_lobbies() -> None:
    details = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if "/accounts/" in path:
            return httpx.Response(200, json={"puuid": "private-puuid-2"})
        if "/league/" in path:
            return httpx.Response(200, json=[])
        if path.endswith("/ids"):
            return httpx.Response(200, json=["BR1_123"])
        details.append(path)
        return httpx.Response(200, json=full_lobby(queue=1160))

    app = create_app(
        riot_settings(sync_cache_seconds=0), riot_transport=httpx.MockTransport(handler)
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        for _ in range(2):
            response = client.post(
                "/api/players/sync",
                json=dict(provider="riot", game_name="Name", tag_line="BR1", limit=10),
            )
            assert response.status_code == 200
        assert len(details) == 1
        assert ObservationRepository(app.state.database).known_keys("riot") == set()
