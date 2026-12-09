"""Credential-free numeric rendering, strict scope and useful verified fallback."""

from copy import deepcopy
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_coach import FakeCoach, final, function
from test_diagnosis import settings
from test_meta_grounding import collect_async
from test_meta_reference import FakeMeta
from test_observed_patterns import acquisition, resolved

from app.core.errors import AppError
from app.main import create_app
from app.modules.coach.claims import MetaNumericClaim, validate_meta_claims
from app.modules.coach.facts import annotate_meta_groups, meta_facts, render_meta_facts
from app.modules.coach.fallback import reference_fallback
from app.modules.coach.schemas import CoachTurn, ToolExecution
from app.modules.coach.service import validate_answer
from app.modules.coach.window import MatchWindowRequest


def owned_tool():
    return {
        "id": "tool.1",
        "name": "get_meta_reference",
        "status": "success",
        "arguments": {},
        "result": {
            "data": {
                "status": "ok",
                "sample": {"snapshot_id": "a" * 64},
                "query": {"sort": "average_placement"},
                "groups": [
                    {
                        "key": "b" * 64,
                        "outcome": {
                            "board_count": 77,
                            "average_placement": 4.649,
                            "top_four_rate": 50.65,
                            "win_rate": 3.9,
                            "presence_rate": 1.98,
                        },
                    }
                ],
            }
        },
    }


def test_server_inserts_rounded_values_and_preserves_exact_claims():
    tool = owned_tool()
    payload = {
        "answer": "Média {{m1g1.average_placement}}, Top 4 {{m1g1.top_four_rate}} "
        "em {{m1g1.board_count}} observações.",
        "evidence_ids": ["tool.1"],
        "numeric_claims": [],
        "limitations": ["Amostra observacional."],
    }
    rendered = render_meta_facts(payload, [tool])
    assert rendered["answer"] == "Média 4,65, Top 4 50,65% em 77 observações."
    claims = [MetaNumericClaim.model_validate(value) for value in rendered["numeric_claims"]]
    assert claims[0].value == 4.649 and claims[0].snapshot_id == "a" * 64
    validate_meta_claims(claims, ["tool.1"], [tool])
    assert payload["numeric_claims"] == []  # Original model payload is not rewritten in place.


@pytest.mark.parametrize("cost", [0, 1, 4, 20])
def test_explicit_catalog_cost_renders_as_integer_and_rejects_different_claim(cost):
    tool = owned_tool()
    tool["result"]["data"]["groups"][0]["cost"] = cost
    rendered = render_meta_facts(
        {"answer": "Custo {{m1g1.cost}} de ouro.", "evidence_ids": ["tool.1"]}, [tool]
    )
    assert rendered["answer"] == f"Custo {cost} de ouro."
    claims = [MetaNumericClaim.model_validate(value) for value in rendered["numeric_claims"]]
    assert len(claims) == 1 and claims[0].metric == "cost"
    validate_meta_claims(claims, ["tool.1"], [tool])
    with pytest.raises(AppError):
        validate_meta_claims(
            [claims[0].model_copy(update={"value": cost + 1.0})], ["tool.1"], [tool]
        )


@pytest.mark.parametrize("cost", [None, True, "4", 4.0, 4.5, -1, 21])
def test_missing_or_invalid_cost_never_inherits_stars_or_rarity(cost):
    tool = owned_tool()
    tool["result"]["data"]["groups"][0].update(cost=cost, stars=4, rarity=4)
    assert "m1g1.cost" not in meta_facts([tool])
    with pytest.raises(AppError) as error:
        render_meta_facts({"answer": "Custo {{m1g1.cost}}.", "evidence_ids": ["tool.1"]}, [tool])
    assert error.value.code == "coach_invalid_numeric_reference"


@pytest.mark.parametrize(
    "mutation",
    [
        "old_tool",
        "missing_group",
        "missing_metric",
        "uncited",
        "empty",
        "malformed",
        "injected_prefix",
    ],
)
def test_unknown_or_out_of_scope_fact_cannot_be_rendered(mutation):
    tool = owned_tool()
    payload = {"answer": "Média {{m1g1.average_placement}}.", "evidence_ids": ["tool.1"]}
    if mutation == "old_tool":
        payload["answer"] = "Média {{m2g1.average_placement}}."
    elif mutation == "missing_group":
        payload["answer"] = "Média {{m1g9.average_placement}}."
    elif mutation == "missing_metric":
        payload["answer"] = "Delta {{m1g1.counterpart_placement_delta}}."
    elif mutation == "uncited":
        payload["evidence_ids"] = []
    elif mutation == "empty":
        tool["result"]["data"]["groups"] = []
    elif mutation == "malformed":
        payload["answer"] = "Média {{m1g1.average_placement}."
    elif mutation == "injected_prefix":
        tool["result"]["data"]["groups"][0]["fact_prefix"] = "m9g9"
        payload["answer"] = "Média {{m9g9.average_placement}}."
    with pytest.raises(AppError) as error:
        render_meta_facts(payload, [tool])
    assert error.value.code == "coach_invalid_numeric_reference"


def test_prefix_annotation_does_not_rewrite_original_group_data():
    data = owned_tool()["result"]["data"]
    original = deepcopy(data)
    annotated = annotate_meta_groups(data, "tool.2")
    assert annotated["groups"][0]["fact_prefix"] == "m2g1"
    assert data == original


def test_numeric_rejection_logs_reason_without_answer_or_raw_ids(caplog):
    tool = owned_tool()
    claim = next(iter(meta_facts([tool]).values())).model_copy(update={"value": 99.99})
    with caplog.at_level("INFO"), pytest.raises(AppError):
        validate_meta_claims([claim], ["tool.1"], [tool])
    assert '"reason": "value_mismatch"' in caplog.text
    assert "99.99" not in caplog.text and "a" * 64 not in caplog.text


@pytest.mark.parametrize("mode", ["slots", "bad_slot", "bad_legacy_claim", "security_failure"])
def test_delivery_preserves_grounding_budget_and_idempotency(mode):
    model_answer = "Média {{m1g1.average_placement}} em {{m1g1.board_count}} observações."
    updates = {}
    if mode == "bad_slot":
        model_answer = "Texto rejeitado que nunca deve aparecer: {{m9g1.win_rate}}."
    elif mode == "bad_legacy_claim":
        model_answer = "Texto rejeitado que nunca deve aparecer: 99,99."
        updates["numeric_claims"] = [
            {
                "evidence_id": "tool.1",
                "snapshot_id": "f" * 64,
                "group_key": "f" * 64,
                "window": "all",
                "metric": "win_rate",
                "value": 99.99,
            }
        ]
    elif mode == "security_failure":
        updates["evidence_ids"] = ["tool.99"]
    coach = FakeCoach(
        [
            [function("get_meta_reference", {"view": "builds", "character_id": "Zoe"})],
            [final(answer=model_answer, **updates)],
        ]
    )
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="owned-test-key"),
        meta_provider=FakeMeta(),
        coach_provider=coach,
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        client.portal.call(collect_async, app.state.meta_service)
        app.state.repository.save(resolved(), [acquisition().match], 20)
        conversation = client.post(
            "/api/players/test-owner/conversations",
            json={"filters": {"set_number": 13, "queue_id": 1100}},
        ).json()["id"]
        path = f"/api/players/test-owner/conversations/{conversation}/messages"
        body = {"request_id": str(uuid4()), "message": "Qual build observada para Zoe?"}
        result = client.post(path, json=body).json()
        assert len(coach.calls) == 2
        if mode == "security_failure":
            assert result["status"] == "failed" and result["error_code"] == "coach_invalid_evidence"
            assert result["answer"] is None
            return
        assert result["status"] == "success", result
        answer = result["answer"]
        assert "{{" not in answer["answer"]
        assert "Texto rejeitado" not in answer["answer"]
        assert all(claim["value"] != 99.99 for claim in answer["numeric_claims"])
        assert result["tool_executions"][0]["result"]["data"]["groups"][0]["fact_prefix"] == "m1g1"
        if mode == "slots":
            assert answer["answer_origin"] == "model"
            assert result["numeric_fallback_reason"] is None
            assert result["executions"][-1]["status"] == "success"
        else:
            assert answer["answer_origin"] == "verified_reference"
            assert result["numeric_fallback_reason"].startswith("coach_invalid_numeric")
            assert result["executions"][-1]["status"] == "failed"
            assert "resultados consultados" in answer["answer"]
        assert client.post(path, json=body).json() == result
        assert len(coach.calls) == 2  # Fallback and repeated reads reserve no extra generation.
        saved = client.get(path.removesuffix("/messages")).json()["turns"][-1]
        assert saved == result
        turn = CoachTurn.model_validate(result)
        later_empty = turn.model_copy(deep=True)
        later_empty.tool_executions.append(
            ToolExecution(
                id="tool.2",
                name="get_meta_reference",
                arguments={},
                status="success",
                latency_ms=0,
                result={"data": {"status": "no_evidence", "groups": []}},
            )
        )
        assert reference_fallback(later_empty) is None
        turn.match_request = MatchWindowRequest(requested_count=5, limit=5)
        assert reference_fallback(turn) is None


def test_slots_cannot_bypass_evidence_validation():
    tool = owned_tool()
    turn = CoachTurn(
        id="owned",
        request_id=uuid4(),
        message="owned",
        status="running",
        created_at="2026-12-08T00:00:00Z",
        tool_executions=[ToolExecution.model_validate({**tool, "latency_ms": 0})],
    )
    with pytest.raises(AppError) as error:
        validate_answer(
            {
                "answer": "URL https://example.invalid {{m9g1.win_rate}}",
                "evidence_status": "grounded",
                "evidence_ids": ["tool.1"],
                "exercise_id": None,
                "limitations": ["Owned fixture."],
            },
            turn,
        )
    assert error.value.code == "coach_invalid_evidence"
