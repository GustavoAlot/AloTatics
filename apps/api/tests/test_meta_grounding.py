"""Owned factual contracts. Replays do not measure real model strategy or prose quality."""

from copy import deepcopy
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from test_coach import FakeCoach, final, function, send
from test_diagnosis import settings
from test_meta_reference import FakeMeta, collect
from test_meta_reference import reference as reference
from test_observed_patterns import acquisition, resolved

from app.core.errors import AppError
from app.main import create_app
from app.modules.coach.claims import MetaNumericClaim, validate_meta_claims
from app.modules.coach.tools import declarations
from app.modules.meta.models import MetaSnapshotRow
from app.modules.meta.schemas import MetaQuery


def test_build_record_filter_and_metadata_are_explicit(reference):
    _, service, provider = reference
    for game in provider.data.values():
        for board in game.boards:
            for unit in board.units:
                unit.item_ids = []
                unit.item_names = (
                    ["Owned_A", "Owned_B", "Owned_C"] if board.placement <= 4 else ["Owned_A"]
                )
    collect(service)
    all_builds = service.report(
        13, "14.24", MetaQuery(view="builds", character_id="Zoe", min_samples=1)
    )
    complete = service.report(
        13, "14.24", MetaQuery(view="builds", character_id="Zoe", min_samples=1, min_item_records=3)
    )
    assert len(all_builds.groups) == 2 and len(complete.groups) == 1
    assert complete.groups[0].item_record_count == 3
    assert complete.metadata.cost_status == "unavailable"
    assert complete.metadata.item_classification == "unavailable"
    assert service.report(13, "99.99", MetaQuery()).status == "unavailable"


@pytest.mark.parametrize(
    "changed",
    [
        None,
        "value",
        "snapshot_id",
        "group_key",
        "window",
        "evidence_id",
        "metric",
        "unreferenced",
        "empty",
        "wrong_tool",
    ],
)
def test_numeric_claim_is_bound_to_actual_current_turn_values(reference, changed):
    _, service, _ = reference
    collect(service)
    data = service.tool_report(13, "14.24", MetaQuery(view="champions", min_samples=1))
    group = data["groups"][0]
    payload = dict(
        evidence_id="tool.1",
        snapshot_id=data["sample"]["snapshot_id"],
        group_key=group["key"],
        window="all",
        metric="win_rate",
        value=group["outcome"]["win_rate"],
    )
    tools = [
        {
            "id": "tool.1",
            "name": "get_meta_reference",
            "status": "success",
            "result": {"data": deepcopy(data)},
        }
    ]
    references = ["tool.1"]
    if changed == "value":
        payload["value"] += 1
    elif changed in {"snapshot_id", "group_key"}:
        payload[changed] = "f" * 64
    elif changed == "window":
        payload["window"] = "recent"
    elif changed == "evidence_id":
        payload["evidence_id"] = "tool.2"
    elif changed == "metric":
        payload["metric"] = "counterpart_placement_delta"
    elif changed == "unreferenced":
        references = []
    elif changed == "empty":
        tools[0]["result"]["data"]["groups"] = []
    elif changed == "wrong_tool":
        tools[0]["name"] = "search_knowledge"
    claims = [MetaNumericClaim.model_validate(payload)]
    if changed:
        with pytest.raises(AppError) as error:
            validate_meta_claims(claims, references, tools)
        assert error.value.code == "coach_invalid_numeric_claim"
    else:
        validate_meta_claims(claims, references, tools)


def test_function_schema_has_no_unresolved_claim_reference():
    schema = declarations()[-1]["parameters_json_schema"]
    assert "$ref" not in str(schema)
    assert "numeric_claims" not in schema["properties"]
    assert "fact_prefix.metric" in schema["properties"]["answer"]["description"]


def test_trend_order_can_select_either_direction(reference):
    _, service, _ = reference
    collect(service)
    for sort in ["improvement", "deterioration"]:
        result = service.report(13, "14.24", MetaQuery(sort=sort, min_samples=1))
        improvements = [group.placement_improvement for group in result.groups]
        assert improvements == sorted(improvements, reverse=sort == "improvement")


def test_coach_pins_reference_while_new_snapshot_is_published():
    coach = FakeCoach(
        [
            [function("get_meta_reference", {"view": "champions", "min_samples": 1})],
            [
                function(
                    "get_meta_reference",
                    {"view": "builds", "character_id": "Zoe", "min_samples": 1},
                )
            ],
            [final()],
        ]
    )
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="owned-test-key"),
        meta_provider=FakeMeta(),
        coach_provider=coach,
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        service = app.state.meta_service
        client.portal.call(collect_async, service)
        first = service.report(13, "14.24", MetaQuery()).sample.snapshot_id
        original = service.tool_report
        invocations = []

        def publish_after_first(*args, **kwargs):
            result = original(*args, **kwargs)
            invocations.append(result["sample"]["snapshot_id"])
            if len(invocations) == 1:
                with service.repository.database.sessions.begin() as session:
                    prior = session.get(MetaSnapshotRow, first)
                    payload = {**prior.payload, "snapshot_id": "b" * 64}
                    session.add(
                        MetaSnapshotRow(
                            id="b" * 64,
                            state="published",
                            set_number=prior.set_number,
                            patch=prior.patch,
                            computed_at=prior.computed_at + 1,
                            payload=payload,
                            lineage={},
                        )
                    )
            return result

        imported = acquisition()
        app.state.repository.save(resolved(), [imported.match], 20)
        conversation = client.post(
            "/api/players/test-owner/conversations",
            json={"filters": {"limit": 10, "set_number": 13, "queue_id": 1100}},
        ).json()["id"]
        with patch.object(service, "tool_report", side_effect=publish_after_first):
            result = send(client, f"/api/players/test-owner/conversations/{conversation}")
        assert result["status"] == "success", result
        assert invocations == [first, first]
        assert service.report(13, "14.24", MetaQuery()).sample.snapshot_id == "b" * 64
        assert (
            service.queries.report(13, "14.24", MetaQuery(), snapshot_id="c" * 64).status
            == "unavailable"
        )


async def collect_async(service):
    from app.modules.meta.schemas import CollectionRequest

    await service.start(CollectionRequest(target_games=10, set_number=13))
    await service.task
