"""Owned simulated provider data: no real credentials, players or live requests."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import event, func, select
from test_coach import FakeCoach, final, function, send
from test_diagnosis import settings
from test_observed_patterns import acquisition, full_lobby, resolved

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.infrastructure.database import Database, migrate
from app.main import create_app
from app.modules.meta.aggregate import composition_definition, definitions, materialize
from app.modules.meta.models import MetaLobbyRow, MetaRunRow, MetaSnapshotRow
from app.modules.meta.ports import RankedSeed
from app.modules.meta.providers.riot import RiotMetaProvider
from app.modules.meta.repository import MetaRepository
from app.modules.meta.schemas import CollectionRequest, MetaQuery
from app.modules.meta.service import MetaService
from app.modules.players.providers.normalize import normalize_acquisition, normalize_lobby
from app.modules.players.providers.riot import RiotClient
from app.modules.players.schemas import Trait


def lobby(index=0, patch_name="14.24"):
    raw = full_lobby(f"BR1_{100 + index}")
    raw["info"]["game_datetime"] = int(
        (datetime.now(UTC) - timedelta(hours=index + 1)).timestamp() * 1000
    )
    raw["info"]["game_version"] = patch_name
    result = normalize_lobby(raw, f"BR1_{100 + index}")
    assert result is not None
    return result


class FakeMeta:
    def __init__(self):
        self.calls = []
        self.failure = None
        self.data = {f"BR1_{100 + i}": lobby(i) for i in range(10)}

    async def seeds(self, permit):
        await permit()
        self.calls.append("ladder")
        return [RankedSeed("private-seed-a", 2000), RankedSeed("private-seed-b", 1900)]

    async def match_ids(self, puuid, start_time, end_time, permit, *, start=0):
        await permit()
        self.calls.append("history")
        return list(self.data)

    async def lobby(self, match_id, permit):
        await permit()
        self.calls.append(match_id)
        if self.failure is not None:
            failure, self.failure = self.failure, None
            raise failure
        return self.data[match_id]


@pytest.fixture
def reference():
    db = Database("sqlite+pysqlite:///:memory:")
    migrate(db.engine)
    provider = FakeMeta()
    service = MetaService(
        MetaRepository(db),
        provider,
        settings(enable_riot_integration=True, riot_api_key="owned-test-key"),
    )
    yield db, service, provider
    db.close()


def collect(service):
    async def run():
        state = await service.start(CollectionRequest(target_games=10, seed_count=2, set_number=13))
        await service.task
        return service.repository.load_run(state.id)[0]

    return asyncio.run(run())


def test_collection_deduplicates_persists_aggregates_and_avoids_player_identities(reference):
    db, service, provider = reference
    result = collect(service)
    assert result.status == "complete", result
    assert result.accepted == 10 and result.candidates == 10
    assert result.requests_reserved == 13
    assert len(provider.calls) == 13
    report = service.report(13, "14.24", MetaQuery(min_samples=1))
    assert report.status == "ok"
    assert report.sample.game_count == 10 and report.sample.board_count == 80
    assert report.groups[0].outcome.win_rate == 12.5
    assert report.groups[0].outcome.average_placement == 4.5
    with db.sessions() as session:
        assert session.scalar(select(func.count()).select_from(MetaLobbyRow)) == 10
        for table, field in [(MetaLobbyRow, "payload"), (MetaRunRow, "checkpoint")]:
            content = json.dumps([getattr(row, field) for row in session.scalars(select(table))])
            for secret in (
                "private-puuid",
                "private-name",
                "private-seed",
                "riotId",
                "private-tag",
            ):
                assert secret not in content
    # Queries read saved groups, never reconstruct all the final boards or contact a provider.
    with patch(
        "app.modules.meta.service.PreparedReference.compute",
        side_effect=AssertionError("recalculation"),
    ):
        assert service.report(13, "14.24", MetaQuery(min_samples=1)).status == "ok"
    second = collect(service)
    assert second.reused == 10 and second.requests_reserved == 3
    with db.sessions() as session:
        assert session.scalar(select(func.count()).select_from(MetaSnapshotRow)) == 1


def test_scope_missing_cost_small_samples_and_unknown_patch_are_explicit(reference):
    _, service, provider = reference
    provider.data = {
        key: value.model_copy(update={"patch": "TFT unknown", "game_version": "TFT unknown"})
        for key, value in provider.data.items()
    }
    collect(service)
    report = service.report(13, None, MetaQuery(min_samples=1, view="champions"))
    assert report.sample.patch is None and report.sample.patch_known is False
    assert any("não identificou" in text for text in report.limitations)
    assert service.report(13, "14.24", MetaQuery()).status == "unavailable"
    assert service.report(19, None, MetaQuery()).status == "unavailable"
    cost = service.report(13, None, MetaQuery(cost=4, view="champions", min_samples=1))
    assert cost.status == "no_evidence" and not cost.groups
    assert cost.reason == "cost_data_unavailable"  # Not an insufficient game sample.
    scarce = service.report(13, None, MetaQuery(min_samples=1000))
    assert scarce.status == "no_evidence" and scarce.reason == "no_groups_meet_filters"
    assert service.report(19, None, MetaQuery()).reason == "no_compatible_snapshot"


@pytest.mark.parametrize("supplied", ["Zoe", "  zOe  ", "TFT13_Zoe", "tft13_zoe"])
def test_character_name_resolves_to_saved_id_without_changing_query_or_threshold(
    reference, supplied
):
    _, service, _ = reference
    collect(service)
    query = MetaQuery(view="builds", character_id=supplied, min_samples=20)
    report = service.report(13, "14.24", query)
    canonical = service.report(
        13, "14.24", MetaQuery(view="builds", character_id="TFT13_Zoe", min_samples=20)
    )
    assert report.status == "ok"
    assert report.query.character_id == supplied.strip() and query.character_id == supplied.strip()
    assert report.query.min_samples == 20
    assert report.groups == canonical.groups
    assert report.groups[0].character_id == "TFT13_Zoe"
    assert report.groups[0].outcome.board_count == 80
    assert report.character_resolution.character_id == "TFT13_Zoe"
    assert report.character_resolution.status == (
        "exact_id" if supplied == "TFT13_Zoe" else "resolved_name"
    )
    scarce = service.report(
        13, "14.24", MetaQuery(view="builds", character_id=supplied, min_samples=1000)
    )
    assert scarce.reason == "no_groups_meet_filters"
    assert scarce.character_resolution.character_id == "TFT13_Zoe"


@pytest.mark.parametrize("supplied", ["Zoe Typo", "%Zoe%", "Zoe' OR 1=1 --"])
def test_unknown_character_is_not_reported_as_insufficient_sample_or_fuzzy_matched(
    reference, supplied
):
    _, service, _ = reference
    collect(service)
    report = service.report(13, "14.24", MetaQuery(view="builds", character_id=supplied))
    assert report.status == "no_evidence" and report.reason == "unknown_character"
    assert not report.groups
    assert report.character_resolution.status == "not_found"
    assert report.character_resolution.character_id is None
    assert not report.character_resolution.candidate_ids


def test_ambiguous_display_name_never_picks_an_arbitrary_id_and_bounds_candidates(reference):
    _, service, provider = reference
    board = provider.data["BR1_100"].boards[0]
    template = board.units[0]
    board.units = [template.model_copy(update={"character_id": f"TFT{i}_Zoe"}) for i in range(1, 8)]
    collect(service)
    report = service.report(13, "14.24", MetaQuery(view="builds", character_id="Zoe"))
    assert report.reason == "ambiguous_character" and not report.groups
    assert report.character_resolution.status == "ambiguous"
    assert report.character_resolution.character_id is None
    assert len(report.character_resolution.candidate_ids) == 5
    assert report.character_resolution.more_candidates is True
    # A supplied canonical ID is explicit even when the display name is ambiguous.
    exact = service.report(13, "14.24", MetaQuery(view="builds", character_id="TFT13_Zoe"))
    assert exact.status == "ok" and exact.character_resolution.status == "exact_id"


def test_name_resolution_cannot_use_a_character_from_another_patch_or_set(reference):
    _, service, provider = reference
    foreign = lobby(20, patch_name="14.23").model_copy(update={"set_number": 19})
    foreign.boards[0].units[0].character_id = "DA_19_Ahri"
    sample, groups, lineage = materialize([("owned-foreign", "f" * 64, foreign)], 1)
    service.repository.publish(sample, foreign.patch, groups, lineage)
    collect(service)
    for set_number, patch_name in [(13, "14.24"), (19, "14.24")]:
        report = service.report(set_number, patch_name, MetaQuery(character_id="Ahri"))
        assert not report.groups
        assert report.reason == (
            "unknown_character" if set_number == 13 else "no_compatible_snapshot"
        )
    valid = service.report(
        19, "14.23", MetaQuery(view="champions", character_id="Ahri", min_samples=1)
    )
    assert valid.character_resolution.character_id == "DA_19_Ahri"
    assert valid.groups[0].outcome.board_count == 1
    assert provider.calls.count("ladder") == 1


def test_personal_comparison_uses_exact_core_even_outside_returned_top_groups(reference):
    _, service, provider = reference
    rare_trait = Trait(name="TFT13_Rare", num_units=7, tier_current=2)
    provider.data["BR1_100"].boards[0].traits = [rare_trait]
    collect(service)
    personal = acquisition().match
    rare = personal.model_copy(update={"traits": [rare_trait]})
    # Same champion and items, but a different dominant trait: must NOT borrow metrics.
    unseen = personal.model_copy(
        update={"traits": [Trait(name="TFT13_Unseen", num_units=7, tier_current=2)]}
    )
    data = service.tool_report(
        13,
        "14.24",
        MetaQuery(compare_recent_count=3, min_samples=1, top_k=1),
        [personal, rare, unseen],
    )
    comparison = data["comparison"]
    assert data["groups"][0]["label"] == "Zoe · Rebelde"
    assert comparison["matched_count"] == 2 and comparison["complete"] is True
    rows = comparison["matches"]
    assert [row["status"] for row in rows] == ["matched", "matched", "not_observed"]
    assert rows[0]["reference"]["board_count"] == 79
    assert rows[1]["core"] == "Zoe · Rare" and rows[1]["reference"]["board_count"] == 1
    assert rows[2]["reference"] is None
    payload = json.dumps(comparison)
    assert personal.id not in payload and "puuid" not in payload
    # Moving the v1 rule into a shared helper must preserve stored group definitions/keys.
    original = next(
        d for view, d in definitions(lobby().boards[0], lobby()) if view == "compositions"
    )
    assert original == {
        "character_id": "TFT13_Zoe",
        "stars": 0,
        "cost": None,
        "label": "Zoe · Rebel",
        "trait": "TFT13_Rebel",
    }
    assert composition_definition(personal.units, personal.traits, 13) == original
    assert provider.calls.count("ladder") == 1  # Comparison never acquires/rebuilds a cohort.


def test_comparison_separates_missing_small_and_incompatible_samples(reference):
    _, service, provider = reference
    rare_trait = Trait(name="TFT13_Rare", num_units=7, tier_current=2)
    provider.data["BR1_100"].boards[0].traits = [rare_trait]
    collect(service)
    personal = acquisition().match
    matches = [
        personal.model_copy(update={"traits": [rare_trait]}),
        personal.model_copy(update={"set_number": 19}),
        personal.model_copy(update={"queue_id": 1090}),
        personal.model_copy(update={"patch": "14.23"}),
        personal.model_copy(update={"units": []}),
    ]
    query = MetaQuery(compare_recent_count=10, min_samples=2)
    comparison = service.tool_report(13, "14.24", query, matches)["comparison"]
    assert comparison["analyzed_count"] == 5 and comparison["complete"] is False
    assert comparison["matched_count"] == 0
    rows = comparison["matches"]
    assert rows[0]["status"] == "below_min_samples"
    assert rows[0]["reference"]["board_count"] == 1
    assert [row["status"] for row in rows[1:]] == ["incompatible_scope"] * 3 + ["missing_board"]
    assert all(row["reference"] is None for row in rows[1:])
    empty = service.tool_report(13, None, query, [])["comparison"]
    assert empty["analyzed_count"] == 0 and empty["matched_count"] == 0


@pytest.mark.parametrize(
    "arguments",
    [
        {"compare_recent_count": 11},
        {"compare_recent_count": True},
        {"compare_recent_count": 5, "view": "champions"},
        {"compare_recent_count": 5, "sort": "improvement"},
        {"compare_recent_count": 5, "character_id": "TFT13_Zoe"},
        {"compare_recent_count": 5, "player_id": "someone-else"},
    ],
)
def test_comparison_arguments_are_bounded_and_cannot_replace_server_scope(arguments):
    with pytest.raises(ValidationError):
        MetaQuery.model_validate(arguments)


def test_comparison_without_player_scope_is_rejected(reference):
    _, service, _ = reference
    with pytest.raises(AppError) as raised:
        service.report(13, None, MetaQuery(compare_recent_count=5))
    assert raised.value.code == "meta_comparison_scope_required"


def test_comparison_evidence_survives_group_output_limit(reference):
    from uuid import uuid4

    from app.modules.analytics.service import build_dashboard
    from app.modules.coach.schemas import CoachTurn
    from app.modules.coach.service import validate_answer
    from app.modules.coach.tools import execute_tool

    _, service, _ = reference
    collect(service)
    personal = acquisition().match
    dash = build_dashboard(
        resolved().profile, [personal] * 10, datetime.now(UTC), 10, None, 13, 1100
    )
    # Exercise the fallback with zero general groups: scoped comparison is still evidence.
    report = service.queries.report(
        13, "14.24", MetaQuery(compare_recent_count=10, min_samples=1000), dash.matches
    )
    assert not report.groups and report.status == "ok"
    assert report.comparison.analyzed_count == 10
    assert all(row.status == "below_min_samples" for row in report.comparison.matches)
    with patch.object(service.queries, "report", return_value=report):
        tool = asyncio.run(
            execute_tool(
                "get_meta_reference",
                {"compare_recent_count": 10, "min_samples": 1000},
                dash,
                "tool.1",
                3,
                set_number=13,
                patch="14.24",
                meta=service,
            )
        )
    assert tool.status == "success", tool
    assert len(json.dumps(tool.result, ensure_ascii=False)) <= 9000
    assert tool.source_snapshot_hash != report.sample.source_hash
    turn = CoachTurn(
        id=str(uuid4()),
        request_id=uuid4(),
        message="Compare minhas comps com a referência",
        status="running",
        created_at=datetime.now(UTC),
        tool_executions=[tool],
    )
    answer = validate_answer(
        {
            "answer": "Os núcleos aparecem na base, mas com menos observações que o mínimo pedido.",
            "evidence_status": "grounded",
            "evidence_ids": ["tool.1"],
            "limitations": ["Abaixo do mínimo de observações; não conclui que sejam ruins."],
        },
        turn,
    )
    assert answer.meta_reference.board_count == 80


def test_failed_request_retains_reservation_and_resume_does_not_refetch_saved_games(reference):
    db, service, provider = reference
    provider.failure = AppError(429, "riot_rate_limited", "Wait", 30)
    state = collect(service)
    assert state.status == "paused" and state.requests_reserved == 4
    assert state.accepted == 0
    with pytest.raises(AppError, match="meta_cooldown"):
        asyncio.run(service.resume(state.id))
    state.retry_at = None
    _, checkpoint = service.repository.load_run(state.id)
    service.repository.save_run(state, checkpoint)

    async def resume():
        await service.resume(state.id)
        await service.task

    asyncio.run(resume())
    current, _ = service.repository.load_run(state.id)
    assert current.status == "complete" and current.requests_reserved == 14
    assert provider.calls.count("ladder") == 1
    with db.sessions() as session:
        assert session.scalar(select(func.count()).select_from(MetaLobbyRow)) == 10


def test_publication_rollback_preserves_previous_snapshot(reference):
    db, service, _ = reference
    collect(service)
    prior = service.report(13, None, MetaQuery(min_samples=1)).sample.source_hash
    new_lobby = lobby(12)
    sample, groups, lineage = materialize(
        [("new-game", content_hash(new_lobby.model_dump(mode="json")), new_lobby)], 2
    )

    def fail(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO meta_stat_groups"):
            raise RuntimeError("controlled write failure")

    event.listen(db.engine, "before_cursor_execute", fail)
    try:
        with pytest.raises(RuntimeError):
            service.repository.publish(sample, new_lobby.patch, groups, lineage)
    finally:
        event.remove(db.engine, "before_cursor_execute", fail)
    assert service.report(13, None, MetaQuery(min_samples=1)).sample.source_hash == prior


def test_improvement_compares_matched_windows_with_real_denominators(reference):
    _, service, provider = reference
    for index, (_key, value) in enumerate(provider.data.items()):
        for board in value.boards:
            board.units[0].character_id = (
                "TFT13_Lux" if board.placement == (1 if index < 5 else 8) else "TFT13_Other"
            )
    collect(service)
    result = service.report(
        13, "14.24", MetaQuery(view="champions", sort="improvement", min_samples=5)
    )
    lux = next(g for g in result.groups if g.character_id == "TFT13_Lux")
    assert lux.placement_improvement == 7
    assert lux.outcome.board_count == lux.previous.board_count == 5
    assert lux.outcome.presence_rate == lux.previous.presence_rate == 12.5


def test_budget_recovery_and_remote_routes_do_not_silently_restart_collection(reference):
    _, service, provider = reference

    async def run():
        state = await service.start(
            CollectionRequest(target_games=10, set_number=13, max_requests=5)
        )
        await service.task
        return service.repository.load_run(state.id)[0]

    state = asyncio.run(run())
    assert state.status == "paused" and state.requests_reserved == 5
    assert state.error_code == "meta_request_budget"
    calls = len(provider.calls)
    service.repository.recover()
    assert len(provider.calls) == calls
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="test"), meta_provider=provider
    )
    with TestClient(app) as client:
        assert (
            client.post("/api/internal/meta/collection", json={"set_number": 13}).status_code == 403
        )
    assert len(provider.calls) == calls


def test_riot_adapter_uses_actual_routes_shared_pacing_and_per_attempt_reservations():
    seen = []

    async def permit():
        seen.append("reserved")

    def handle(request):
        assert request.headers["X-Riot-Token"] == "test-riot-key"
        assert "test-riot-key" not in str(request.url)
        assert seen[-1] == "reserved"
        if request.url.path.endswith(("/challenger", "/grandmaster", "/master")):
            assert request.url.host == "br1.api.riotgames.com"
            if not request.url.path.endswith("/challenger"):
                return httpx.Response(
                    200, json={"tier": request.url.path.rsplit("/", 1)[1].upper(), "entries": []}
                )
            return httpx.Response(
                200,
                json={
                    "queue": "RANKED_TFT",
                    "tier": "CHALLENGER",
                    "entries": [
                        {"puuid": "second", "leaguePoints": 100},
                        {"puuid": "first", "leaguePoints": 200},
                    ],
                },
            )
        assert request.url.host == "americas.api.riotgames.com"
        if request.url.path.endswith("/ids"):
            assert request.url.params["count"] == "100" and request.url.params["startTime"] == "10"
            return httpx.Response(200, json=["BR1_100", "BR1_100"])
        return httpx.Response(200, json=full_lobby("BR1_100"))

    async def run():
        client = RiotClient(
            settings(
                enable_riot_integration=True,
                riot_api_key="test-riot-key",
                riot_request_interval_seconds=0,
            ),
            transport=httpx.MockTransport(handle),
        )
        adapter = RiotMetaProvider(client)
        try:
            assert (await adapter.seeds(permit))[0].puuid == "first"
            assert await adapter.match_ids("first", 10, 20, permit) == ["BR1_100"]
            assert len((await adapter.lobby("BR1_100", permit)).boards) == 8
            assert len(seen) == 5
        finally:
            await client.close()

    asyncio.run(run())


def test_coach_and_diagnostic_use_published_reference_with_server_owned_scope():
    from app.modules.diagnostics.schemas import DiagnosisQuery

    provider = FakeMeta()
    coach = FakeCoach([[function("get_meta_reference", {"compare_recent_count": 5})], [final()]])
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="test", ai_max_context_chars=24000),
        meta_provider=provider,
        coach_provider=coach,
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        started = client.post(
            "/api/internal/meta/collection",
            json={"set_number": 13, "target_games": 10, "seed_count": 2},
        )
        assert started.status_code == 202

        async def finished():
            await app.state.meta_service.task

        client.portal.call(finished)
        raw = full_lobby()
        imported = normalize_acquisition(raw, "private-puuid-2", "BR1_123")
        app.state.repository.save(resolved(), [imported.match], 20)
        conversation = client.post(
            "/api/players/test-owner/conversations",
            json={"filters": {"limit": 10, "set_number": 13, "queue_id": 1100}},
        ).json()
        path = f"/api/players/test-owner/conversations/{conversation['id']}"
        result = send(client, path, "Minhas composições aparecem na referência de alto elo?")
        assert result["status"] == "success", result
        assert result["answer"]["meta_reference"]["game_count"] == 10
        tool = result["tool_executions"][0]
        assert tool["name"] == "get_meta_reference" and tool["source_snapshot_hash"]
        assert tool["result"]["data"]["sample"]["set_number"] == 13
        comparison = tool["result"]["data"]["comparison"]
        assert comparison["requested_count"] == 5 and comparison["analyzed_count"] == 1
        assert comparison["matched_count"] == 1 and comparison["complete"] is False
        assert tool["result"]["scope"]["queue_id"] == 1100
        context = app.state.diagnosis_service.context("test-owner", DiagnosisQuery(limit=10))
        evidence = next(e for e in context.evidence if e.id == "patterns.meta_reference")
        assert evidence.data["sample"]["set_number"] == 13
        assert context.meta_reference.game_count == 10
        assert "private-seed" not in context.payload
        invalid = client.post(
            "/api/internal/meta/collection", json={"set_number": 13, "target_games": 100000}
        )
        assert invalid.status_code == 422
        unscoped = client.post(
            "/api/internal/meta/query?set_number=13", json={"compare_recent_count": 5}
        )
        assert unscoped.status_code == 422


def test_coach_persists_resolved_build_query_with_actual_evidence():
    coach = FakeCoach(
        [
            [function("get_meta_reference", {"view": "builds", "character_id": "Zoe"})],
            [final()],
        ]
    )
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="test"),
        meta_provider=FakeMeta(),
        coach_provider=coach,
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        assert (
            client.post(
                "/api/internal/meta/collection", json={"set_number": 13, "target_games": 10}
            ).status_code
            == 202
        )

        async def finished():
            await app.state.meta_service.task

        client.portal.call(finished)
        imported = acquisition()
        app.state.repository.save(resolved(), [imported.match], 20)
        created = client.post(
            "/api/players/test-owner/conversations",
            json={"filters": {"limit": 10, "set_number": 13, "queue_id": 1100}},
        ).json()
        path = f"/api/players/test-owner/conversations/{created['id']}"
        result = send(client, path, "Qual build aparece para Zoe?")
        assert result["status"] == "success", result
        assert result["executions"][0]["prompt_version"] == "3.11.0"
        tool = result["tool_executions"][0]
        assert tool["arguments"]["character_id"] == "Zoe"
        assert tool["arguments"]["min_samples"] == 20
        assert tool["result"]["data"]["character_resolution"]["character_id"] == "TFT13_Zoe"
        assert tool["result"]["data"]["groups"][0]["outcome"]["board_count"] == 80
        assert result["answer"]["meta_reference"]["game_count"] == 10
        saved = client.get(path).json()["turns"][-1]
        assert saved["tool_executions"] == result["tool_executions"]


def test_unavailable_reference_cannot_ground_answer_or_override_player_scope():
    from uuid import uuid4

    from app.modules.analytics.service import build_dashboard
    from app.modules.coach.schemas import CoachTurn
    from app.modules.coach.service import answer_references
    from app.modules.coach.tools import execute_tool
    from app.modules.players.providers.demo import DemoMatchProvider

    demo = DemoMatchProvider()
    player = demo.players[0]
    dash = build_dashboard(player, demo.matches[player.id], datetime.now(UTC), 10, None, 13, 1100)
    bad = asyncio.run(execute_tool("get_meta_reference", {"set_number": 19}, dash, "tool.1", 3))
    assert bad.error_code == "tool_invalid_arguments"
    empty = asyncio.run(execute_tool("get_meta_reference", {}, dash, "tool.1", 3))
    turn = CoachTurn(
        id=str(uuid4()),
        request_id=uuid4(),
        message="test",
        status="running",
        created_at=datetime.now(UTC),
        tool_executions=[empty],
    )
    assert not answer_references(turn)[0]


def test_pause_cancels_collection_without_publishing_or_refunding(reference):
    _, service, provider = reference
    started = asyncio.Event()

    async def slow_seeds(permit):
        await permit()
        started.set()
        await asyncio.sleep(30)

    provider.seeds = slow_seeds

    async def run():
        state = await service.start(CollectionRequest(set_number=13, target_games=10))
        await started.wait()
        return await service.pause(state.id)

    state = asyncio.run(run())
    assert state.status == "paused" and state.error_code == "meta_interrupted"
    assert state.requests_reserved == 1 and state.snapshot_count == 0


def test_failed_acquisition_commit_does_not_advance_checkpoint(reference):
    db, service, provider = reference

    def fail(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO meta_lobbies"):
            raise RuntimeError("controlled acquisition failure")

    event.listen(db.engine, "before_cursor_execute", fail)
    try:
        state = collect(service)
    finally:
        event.remove(db.engine, "before_cursor_execute", fail)
    assert state.status == "paused" and state.accepted == state.examined == 0
    assert state.requests_reserved == 4
    _, checkpoint = service.repository.load_run(state.id)
    assert checkpoint["cursor"] == 0 and checkpoint["accepted"] == []

    async def resume():
        await service.resume(state.id)
        await service.task

    asyncio.run(resume())
    assert service.repository.load_run(state.id)[0].accepted == 10


def test_paginated_discovery_is_bounded_and_deduplicated_across_seeds(reference):
    _, service, provider = reference
    provider.data = {f"BR1_{100 + i}": lobby(i) for i in range(200)}
    pages = []

    async def paginated(puuid, start_time, end_time, permit, *, start=0):
        await permit()
        pages.append(start)
        return list(provider.data)[start : start + 100]

    provider.match_ids = paginated

    async def run():
        state = await service.start(
            CollectionRequest(set_number=13, target_games=200, lookback_days=14, seed_count=2)
        )
        await service.task
        return service.repository.load_run(state.id)[0]

    state = asyncio.run(run())
    assert state.status == "complete" and state.accepted == state.candidates == 200
    assert pages == [0, 0, 100, 100]
    assert state.requests_reserved == 205


def test_identical_unit_copies_do_not_duplicate_group_outcomes(reference):
    _, service, provider = reference
    for value in provider.data.values():
        for board in value.boards:
            board.units.append(board.units[0].model_copy(deep=True))
    collect(service)
    result = service.report(13, "14.24", MetaQuery(view="champions", min_samples=1))
    assert result.groups[0].outcome.board_count == 80
    assert result.groups[0].outcome.win_rate == 12.5


def test_expired_checkpoint_cannot_be_resumed_as_a_fresh_collection(reference):
    _, service, provider = reference
    state = collect(service)
    state.status = "paused"
    _, checkpoint = service.repository.load_run(state.id)
    checkpoint["end_time"] = int((datetime.now(UTC) - timedelta(days=15)).timestamp())
    service.repository.save_run(state, checkpoint)
    calls = len(provider.calls)
    with pytest.raises(AppError, match="meta_expired_run"):
        asyncio.run(service.resume(state.id))
    assert len(provider.calls) == calls
