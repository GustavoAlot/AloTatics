"""Owned cohorts verify context, paired denominators and lobby-cluster uncertainty."""

import asyncio
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import delete, event, func, select
from test_coach import FakeCoach, final, function, send
from test_diagnosis import settings
from test_meta_reference import FakeMeta, collect
from test_meta_reference import reference as reference
from test_observed_patterns import acquisition, resolved

from app.core.errors import AppError
from app.main import create_app
from app.modules.meta.aggregate import materialize
from app.modules.meta.models import MetaGroupRow, MetaLobbyRow, MetaSnapshotRow
from app.modules.meta.schemas import MetaQuery, ReferenceSample
from app.modules.meta.statistics import GroupAccumulator
from app.modules.players.observations import lobby_key
from app.modules.players.schemas import Trait, Unit


def contextual_cohort(provider):
    for game in provider.data.values():
        for board in game.boards:
            early = board.placement <= 4
            board.units[0].item_ids = []
            board.units[0].item_names = ["TFT_Item_A" if early else "TFT_Item_B"]
            board.traits.append(
                Trait(
                    name="TFT13_Arcanist",
                    num_units=2 if early else 4,
                    tier_current=1 if early else 2,
                )
            )
            if early:
                board.units.extend([Unit(character_id="TFT13_Garen", tier=2)] * 2)


def core_key(service):
    report = service.report(13, "14.24", MetaQuery(view="compositions", min_samples=1))
    return next(group.key for group in report.groups if group.character_id == "TFT13_Zoe")


def test_context_items_builds_and_units_use_exact_core_and_disjoint_complements(reference):
    _, service, provider = reference
    contextual_cohort(provider)
    collect(service)
    key = core_key(service)
    for view in ("composition_items", "composition_builds"):
        report = service.report(
            13,
            "14.24",
            MetaQuery(
                view=view,
                composition_key=key,
                character_id="zoe",
                stars=2,
                sort="average_placement",
            ),
        )
        assert report.status == "ok" and len(report.groups) == 2
        better, worse = report.groups
        assert better.composition_label == "Zoe · Rebel" and better.composition_key == key
        assert better.item_names == ["TFT_Item_A"] and worse.item_names == ["TFT_Item_B"]
        assert better.context_board_count == 80 and better.context_presence_rate == 50
        assert better.outcome.board_count == worse.outcome.board_count == 40
        assert better.outcome.average_placement == 2.5 and worse.outcome.average_placement == 6.5
        assert better.statistics.placement_counts == [10, 10, 10, 10, 0, 0, 0, 0]
        assert better.statistics.placement_stddev == pytest.approx(1.118)
        assert better.statistics.median_placement == 2.5
        assert worse.statistics.bottom_two_rate == 50.0
        assert better.statistics.contributing_games == 10  # Not forty independent games.
        assert better.statistics.uncertainty_status == "too_few_lobbies"
        assert better.statistics.mean_placement_interval is None
    report = service.report(
        13, "14.24", MetaQuery(view="composition_units", character_id="garen", composition_key=key)
    )
    assert len(report.groups) == 1
    group = report.groups[0]
    assert group.unit_present is True
    assert group.outcome.board_count == group.counterpart.board_count == 40
    assert group.outcome.top_four_rate == 100 and group.counterpart.top_four_rate == 0
    assert group.counterpart_statistics.median_placement == 6.5
    assert group.counterpart_small_sample is False
    assert group.counterpart_placement_delta == -4.0
    assert group.counterpart_top_four_delta == 100.0
    # Duplicate copies of Garen did not double the board outcomes.
    assert group.outcome.board_count + group.counterpart.board_count == 80
    risk = service.report(
        13, "14.24", MetaQuery(view="composition_items", character_id="zoe", sort="bottom_two_rate")
    )
    assert risk.groups[0].statistics.bottom_two_rate == 0


def test_trait_tiers_and_counts_are_separate_and_do_not_claim_monotonic_improvement(reference):
    _, service, provider = reference
    contextual_cohort(provider)
    collect(service)
    report = service.report(
        13, "14.24", MetaQuery(view="traits", trait_name="arcanist", min_samples=1)
    )
    assert report.trait_resolution.trait == "TFT13_Arcanist"
    assert {(group.trait_tier, group.trait_units) for group in report.groups} == {(1, 2), (2, 4)}
    rows = {group.trait_units: group for group in report.groups}
    assert rows[2].outcome.average_placement == 2.5
    assert rows[4].outcome.average_placement == 6.5
    missing = service.report(13, "14.24", MetaQuery(view="traits", trait_name="not-a-trait"))
    assert missing.reason == "unknown_trait" and not missing.groups
    wrong_core = service.report(
        13, "14.24", MetaQuery(view="composition_items", composition_key="f" * 64)
    )
    assert wrong_core.reason == "unknown_composition"


def test_same_champion_and_trait_in_another_core_cannot_leak_into_specific_comparison(reference):
    _, service, provider = reference
    contextual_cohort(provider)
    for game in provider.data.values():
        for board in game.boards:
            if board.placement > 4:
                board.units.append(
                    Unit(character_id="TFT13_Garen", tier=3, item_names=["TankA", "TankB", "TankC"])
                )
    collect(service)
    broad = service.report(
        13, None, MetaQuery(view="composition_items", character_id="zoe", trait_name="Rebel")
    )
    assert {group.composition_label for group in broad.groups} == {"Zoe · Rebel", "Garen · Rebel"}
    specific = service.report(
        13,
        None,
        MetaQuery(view="composition_items", character_id="zoe", composition_key=core_key(service)),
    )
    assert len(specific.groups) == 1
    assert specific.groups[0].composition_label == "Zoe · Rebel"
    assert specific.groups[0].item_names == ["TFT_Item_A"]
    assert specific.groups[0].outcome.board_count == 40


def test_contestation_counts_final_boards_but_uses_games_for_context_frequency(reference):
    _, service, provider = reference
    provider.data = dict(list(provider.data.items())[:3])
    for index, game in enumerate(provider.data.values(), 1):
        for board in game.boards:
            if board.placement > index:
                board.units[0].character_id = "TFT13_Lux"
    collect(service)
    report = service.report(
        13,
        "14.24",
        MetaQuery(view="contestation", composition_key=core_key(service), min_samples=1, top_k=8),
    )
    assert {group.contest_size for group in report.groups} == {1, 2, 3}
    for group in report.groups:
        assert group.statistics.contributing_games == 1
        assert group.outcome.board_count == group.contest_size
        assert group.context_game_rate == pytest.approx(33.33)
    assert sum(group.outcome.board_count for group in report.groups) == 6


def test_context_never_changes_base_core_key_or_trend_denominator(reference):
    _, service, provider = reference
    contextual_cohort(provider)
    collect(service)
    report = service.report(
        13,
        "14.24",
        MetaQuery(view="composition_items", character_id="zoe", sort="improvement", min_samples=5),
    )
    assert len(report.groups) == 2
    for group in report.groups:
        assert group.outcome.board_count == group.previous.board_count == 20
        assert group.outcome.presence_rate == group.previous.presence_rate == 50
        assert group.placement_improvement == 0


def test_cluster_interval_matches_hand_computed_grouped_residual_variance():
    accumulator = GroupAccumulator()
    for _ in range(15):
        accumulator.add_game([1, 1, 0, 0, 0, 0, 0, 0])
        accumulator.add_game([0, 0, 0, 0, 0, 0, 1, 1])
    result = accumulator.statistics()
    # N=60, G=30, residual sums +/-6: variance=(30/29)*1080/3600.
    assert result.contributing_games == 30
    assert result.mean_placement_interval.lower == pytest.approx(3.408)
    assert result.mean_placement_interval.upper == pytest.approx(5.592)
    assert result.median_placement == 4.5
    assert result.placement_stddev == pytest.approx(3.041)
    assert result.bottom_two_rate == 50


def test_scarce_without_unit_group_cannot_produce_a_precise_impact_delta(reference):
    _, service, provider = reference
    for game in provider.data.values():
        for board in game.boards:
            board.units.append(Unit(character_id="TFT13_Garen", tier=1))
    provider.data["BR1_100"].boards[0].units.pop()
    collect(service)
    report = service.report(13, None, MetaQuery(view="composition_units", character_id="garen"))
    row = report.groups[0]
    assert row.outcome.board_count == 79 and row.counterpart.board_count == 1
    assert row.counterpart_small_sample is True
    assert row.counterpart_placement_delta is None and row.counterpart_top_four_delta is None


@pytest.mark.parametrize(
    "with_count,total_games,status",
    [
        (1, 10, "insufficient_with"),
        (12, 3, "insufficient_both"),
        (40, 10, "sufficient"),
    ],
)
def test_comparison_support_is_symmetric(reference, with_count, total_games, status):
    _, service, provider = reference
    provider.data = dict(list(provider.data.items())[:total_games])
    remaining = with_count
    for game in provider.data.values():
        for board in game.boards:
            if remaining:
                board.units.append(Unit(character_id="TFT13_Garen", tier=1))
                remaining -= 1
    collect(service)
    row = service.report(
        13, None, MetaQuery(view="composition_units", character_id="garen", min_samples=1)
    ).groups[0]
    assert row.comparison_status == status
    assert (row.counterpart_placement_delta is not None) == (status == "sufficient")


def test_zero_cluster_variation_never_becomes_false_certainty():
    accumulator = GroupAccumulator()
    for _ in range(30):
        accumulator.add_game([1] * 8)
    result = accumulator.statistics()
    assert result.uncertainty_status == "no_observed_variation"
    assert result.mean_placement_interval is None
    assert result.placement_counts == [30] * 8
    assert result.bottom_two_rate == 25
    with pytest.raises(ValueError):
        GroupAccumulator().statistics()


@pytest.mark.parametrize(
    "arguments",
    [
        {"view": "traits", "stars": 2},
        {"view": "contestation", "character_id": "Zoe"},
        {"view": "items", "trait_name": "Rebel"},
        {"view": "traits", "composition_key": "a" * 64},
        {"view": "composition_units", "cost": 4},
        {"compare_recent_count": 5, "trait_name": "Rebel"},
        {"view": "composition_items", "composition_key": "arbitrary SQL"},
    ],
)
def test_unsupported_context_filters_are_rejected_instead_of_silently_ignored(arguments):
    with pytest.raises(ValidationError):
        MetaQuery.model_validate(arguments)


def publish_legacy_only(db, service, provider):
    collect(service)
    games = [
        (lobby_key("riot", identifier), service.repository.lobby(identifier))
        for identifier in provider.data
    ]
    from app.core.provenance import content_hash

    with patch("app.modules.meta.aggregate.ALGORITHM", "equipped-core-trait-v1"):
        sample, groups, lineage = materialize(
            [(key, content_hash(game.model_dump(mode="json")), game) for key, game in games], 2
        )
    sample = sample.model_copy(update={"statistics_version": 1})
    groups = [
        group
        for group in groups
        if group["view"] in {"compositions", "champions", "builds", "items"}
    ]
    for group in groups:
        group["details"].pop("statistics", None)
    with db.sessions.begin() as session:
        session.execute(delete(MetaGroupRow))
        session.execute(delete(MetaSnapshotRow))
    service.repository.publish(sample, "14.24", groups, lineage)
    return sample


def test_explicit_rebuild_publishes_versioned_statistics_without_new_provider_calls(reference):
    db, service, provider = reference
    previous = publish_legacy_only(db, service, provider)
    assert (
        service.report(13, None, MetaQuery(view="traits")).reason == "statistics_not_materialized"
    )
    calls = list(provider.calls)
    result = asyncio.run(service.rebuild(13, "14.24"))
    assert result.sample.statistics_version == 3
    assert result.sample.snapshot_id != previous.snapshot_id
    assert result.sample.source_hash != previous.source_hash
    assert result.sample.newest_game_at == previous.newest_game_at
    assert provider.calls == calls
    assert service.report(13, None, MetaQuery(view="traits")).status == "ok"
    with db.sessions() as session:
        assert session.scalar(select(func.count()).select_from(MetaSnapshotRow)) == 2
        old = session.get(MetaSnapshotRow, previous.snapshot_id)
        assert ReferenceSample.model_validate(old.payload).statistics_version == 1
    with patch(
        "app.modules.meta.service.PreparedReference.compute",
        side_effect=AssertionError("unneeded rebuild"),
    ):
        repeated = asyncio.run(service.rebuild(13, "14.24"))
    assert repeated.sample == result.sample


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_rebuild_rejects_missing_or_changed_source_and_keeps_old_publication(reference, damage):
    db, service, provider = reference
    previous = publish_legacy_only(db, service, provider)
    with db.sessions.begin() as session:
        row = session.scalar(select(MetaLobbyRow).limit(1))
        if damage == "missing":
            session.delete(row)
        else:
            row.payload = {**row.payload, "duration_seconds": 1}
    with pytest.raises(AppError) as raised:
        asyncio.run(service.rebuild(13, "14.24"))
    assert raised.value.code == (
        "meta_source_expired" if damage == "missing" else "meta_source_changed"
    )
    assert service.report(13, None, MetaQuery()).sample.snapshot_id == previous.snapshot_id


def test_rebuild_publication_failure_preserves_prior_and_hides_failed_stage(reference):
    db, service, provider = reference
    previous = publish_legacy_only(db, service, provider)

    def fail(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO meta_stat_groups"):
            raise RuntimeError("owned publication failure")

    event.listen(db.engine, "before_cursor_execute", fail)
    try:
        with pytest.raises(RuntimeError):
            asyncio.run(service.rebuild(13, "14.24"))
    finally:
        event.remove(db.engine, "before_cursor_execute", fail)
    assert service.report(13, None, MetaQuery()).sample.snapshot_id == previous.snapshot_id
    with db.sessions() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(MetaSnapshotRow)
                .where(MetaSnapshotRow.state == "published")
            )
            == 1
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(MetaSnapshotRow)
                .where(MetaSnapshotRow.state == "failed")
            )
            == 1
        )


def test_aggregate_row_and_time_bounds_abort_before_publication(reference):
    _, service, provider = reference
    games = [(key, "f" * 64, game) for key, game in provider.data.items()]
    with patch("app.modules.meta.aggregate.MAX_GROUP_ROWS", 1), pytest.raises(ValueError):
        materialize(games, 2)
    with patch("app.modules.meta.aggregate.MATERIALIZE_SECONDS", 0), pytest.raises(TimeoutError):
        materialize(games, 2)


def test_rebuild_lock_excludes_collection_and_settles_cancelled_publication(reference):
    _, service, _ = reference
    collect(service)

    async def run():
        started, release = asyncio.Event(), asyncio.Event()
        original = service._rebuild

        async def controlled(function, *args):
            started.set()
            await release.wait()
            return function(*args)

        with patch("app.modules.meta.service.run_in_threadpool", side_effect=controlled):
            rebuild = asyncio.create_task(service.rebuild(13, None))
            await started.wait()
            from app.modules.meta.schemas import CollectionRequest

            with pytest.raises(AppError) as raised:
                await service.start(CollectionRequest(set_number=13, target_games=10))
            assert raised.value.code == "meta_collection_busy"
            with pytest.raises(AppError):
                await service.rebuild(13, None)
            rebuild.cancel()
            await asyncio.sleep(0)
            assert not rebuild.done()
            release.set()
            with pytest.raises(asyncio.CancelledError):
                await rebuild
        assert service.rebuild_task.done() and not service.operation_lock.locked()
        assert original(13, None).sample.statistics_version == 3

    asyncio.run(run())


def test_contextual_tools_and_rebuild_private_http_preserve_scope_and_evidence():
    provider = FakeMeta()
    contextual_cohort(provider)
    for game in provider.data.values():
        for board in game.boards:
            board.units.extend(
                Unit(character_id=f"TFT13_Owned{i}_" + "x" * 60, tier=1) for i in range(45)
            )
    coach = FakeCoach(
        [
            [function("get_meta_reference", {"view": "compositions"})],
            [
                function(
                    "get_meta_reference",
                    {"view": "composition_items", "character_id": "zoe", "trait_name": "rebel"},
                )
            ],
            [final(evidence_ids=["tool.1", "tool.2"])],
        ]
    )
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="owned-test-key"),
        meta_provider=provider,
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
        calls = list(provider.calls)
        # Private access stays enabled; rebuilding saved data does not need a provider key.
        app.state.settings.riot_api_key = SecretStr("")
        rebuilt = client.post("/api/internal/meta/rebuild?set_number=13")
        assert rebuilt.status_code == 200, rebuilt.text
        assert rebuilt.json()["sample"]["statistics_version"] == 3
        assert provider.calls == calls
        app.state.repository.save(resolved(), [acquisition().match], 20)
        conversation = client.post(
            "/api/players/test-owner/conversations",
            json={"filters": {"limit": 10, "set_number": 13, "queue_id": 1100}},
        ).json()
        result = send(
            client,
            f"/api/players/test-owner/conversations/{conversation['id']}",
            "Quais itens aparecem na Zoe com Rebel?",
        )
        assert result["status"] == "success", result
        assert result["executions"][0]["prompt_version"] == "3.11.0"
        assert len(result["executions"]) == 3
        assert all(execution["context_chars"] <= 24000 for execution in result["executions"])
        first = result["tool_executions"][0]["result"]["data"]
        assert any("Exemplos de quadros omitidos" in text for text in first["limitations"])
        assert first["groups"][0]["statistics"]["contributing_games"] == 10
        data = result["tool_executions"][1]["result"]["data"]
        assert data["trait_resolution"]["trait"] == "TFT13_Rebel"
        assert data["groups"][0]["composition_label"] == "Zoe · Rebel"
        assert data["groups"][0]["statistics"]["contributing_games"] == 10
        assert result["answer"]["meta_reference"]["board_count"] == 80
        assert "private-puuid" not in str(data)
    with TestClient(app, base_url="http://localhost", client=("203.0.113.8", 123)) as remote:
        assert remote.post("/api/internal/meta/rebuild?set_number=13").status_code == 403
