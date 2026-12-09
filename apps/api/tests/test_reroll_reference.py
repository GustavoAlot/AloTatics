"""Owned final boards test candidate selection, grounding and strategy-aware fallback."""

import asyncio
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_coach import FakeCoach, final, function, send
from test_diagnosis import settings
from test_meta_reference import reference as reference
from test_observed_patterns import acquisition, resolved

from app.main import create_app
from app.modules.coach.claims import validate_meta_claims
from app.modules.coach.fallback import reference_fallback
from app.modules.coach.schemas import CoachTurn, ToolExecution
from app.modules.knowledge.corpus import load_documents
from app.modules.knowledge.lexical import lexical_hits
from app.modules.meta.schemas import CollectionRequest, MetaQuery
from app.modules.players.schemas import Trait, Unit


@pytest.fixture
def reroll_reference(reference):
    _, service, provider = reference
    for game in provider.data.values():
        game.set_number = 19
        game.patch = "unknown"
        for board in game.boards:
            board.units = [
                Unit(character_id="DA_Jax19", tier=3, item_names=["DA_GuinsoosRageblade"] * 3),
                Unit(character_id="DA_Neeko19", tier=3, item_names=["DA_WarmogsArmor"] * 3),
                Unit(character_id="DA_Viego19", tier=3, item_names=["DA_Bloodthirster"] * 3),
                Unit(character_id="DA_19_Ahri", tier=3, item_names=["DA_BlueBuff"] * 3),
                Unit(character_id="DA_Kaisa19", tier=2, item_names=["DA_KrakensFury"] * 3),
                Unit(character_id="DA_Gragas19", tier=3, item_names=["DA_WarmogsArmor"] * 2),
                Unit(character_id="DA_Unknown", tier=3, item_names=["DA_BlueBuff"] * 3),
            ]
            board.traits = [Trait(name="DA_KDA19", num_units=5, tier_current=2)]

    async def collect():
        await service.start(CollectionRequest(target_games=10, set_number=19))
        await service.task

    asyncio.run(collect())
    return service


def test_reroll_query_excludes_high_cost_unknown_cost_two_stars_and_partial_items(reroll_reference):
    query = MetaQuery(view="builds", strategy="reroll", sort="average_placement", top_k=8)
    assert query.stars == 3 and query.min_item_records == 3
    report = reroll_reference.report(19, None, query)
    assert {group.character_id for group in report.groups} == {
        "DA_Jax19",
        "DA_Neeko19",
        "DA_Viego19",
    }
    for group in report.groups:
        assert group.cost in {1, 2, 3} and group.stars == 3
        assert group.outcome.board_count == 80 and group.outcome.average_placement == 4.5
    # Defensive itemization stays eligible; mixed-cost pieces can both be candidates.
    assert any(group.character_id == "DA_Neeko19" for group in report.groups)
    core = reroll_reference.report(19, None, MetaQuery()).groups[0]
    scoped = reroll_reference.report(
        19,
        None,
        MetaQuery(
            view="composition_builds",
            strategy="reroll",
            composition_key=core.key,
            character_id="jax",
            cost=2,
        ),
    )
    assert len(scoped.groups) == 1 and scoped.groups[0].context_board_count == 80
    assert (
        reroll_reference.report(19, None, query.model_copy(update={"cost": 1})).groups[0].cost == 1
    )


@pytest.mark.parametrize(
    "values",
    [
        {"view": "compositions"},
        {"view": "champions"},
        {"view": "builds", "stars": 2},
        {"view": "builds", "cost": 4},
        {"view": "builds", "min_item_records": 1},
    ],
)
def test_contradictory_reroll_filters_fail_validation(values):
    with pytest.raises(ValidationError):
        MetaQuery(strategy="reroll", **values)


def turn_from_data(data, message="Tem alguma comp boa de slow row no meta?"):
    return CoachTurn(
        id="owned",
        request_id=uuid4(),
        message=message,
        status="running",
        created_at="2026-12-09T00:00:00Z",
        tool_executions=[
            ToolExecution(
                id="tool.1",
                name="get_meta_reference",
                arguments={},
                status="success",
                latency_ms=0,
                result={"data": data},
            )
        ],
    )


def test_fallback_does_not_offer_generic_four_cost_compositions_as_slow_roll(reroll_reference):
    data = reroll_reference.tool_report(19, None, MetaQuery())
    answer = reference_fallback(turn_from_data(data))
    assert answer.evidence_status == "insufficient" and not answer.numeric_claims
    assert "Ahri" not in answer.answer and "resultados gerais" in answer.answer


def test_fallback_keeps_original_fact_indices_after_filtering_candidates(reroll_reference):
    data = reroll_reference.report(19, None, MetaQuery(view="builds", top_k=8)).model_dump(
        mode="json"
    )
    high = next(group for group in data["groups"] if group["character_id"] == "DA_19_Ahri")
    low = next(group for group in data["groups"] if group["character_id"] == "DA_Jax19")
    data["groups"] = [high, low]
    turn = turn_from_data(data)
    answer = reference_fallback(turn)
    assert "Ahri" not in answer.answer and "Jax (custo 2 de ouro)" in answer.answer
    assert "(3 estrelas)" in answer.answer
    assert all(claim.group_key == low["key"] for claim in answer.numeric_claims)
    validate_meta_claims(
        answer.numeric_claims, answer.evidence_ids, [t.model_dump() for t in turn.tool_executions]
    )


def test_native_reroll_flow_retrieves_guide_and_scoped_builds_within_existing_budget(
    reroll_reference,
):
    question = "slow row custo níveis três estrelas"
    docs = [
        d
        for d in load_documents()
        if d.category == "strategy" and d.set_number in {None, 19} and d.patch is None
    ]
    source = next(
        hit
        for hit in lexical_hits(question, docs, 3)
        if hit.document_id == "reroll-cost-stars-levels"
    )
    coach = FakeCoach(
        [
            [
                function("search_knowledge", {"query": question, "category": "strategy"}),
                function(
                    "get_meta_reference",
                    {"view": "builds", "strategy": "reroll", "sort": "average_placement"},
                ),
            ],
            [
                function(
                    "get_meta_reference",
                    {
                        "view": "composition_builds",
                        "strategy": "reroll",
                        "character_id": "Jax",
                        "sort": "average_placement",
                    },
                )
            ],
            [
                final(
                    evidence_ids=["tool.1", "tool.3"],
                    source_ids=[source.id],
                    answer="Jax é um candidato de custo {{m3g1.cost}} em {{m3g1.stars}} estrelas, "
                    "com média {{m3g1.average_placement}}. Isso não revela quando rolou.",
                )
            ],
        ]
    )
    app = create_app(
        settings(
            enable_riot_integration=True,
            riot_api_key="owned-test-key",
            coach_max_context_chars=48000,
        ),
        coach_provider=coach,
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        app.state.coach_service.meta = reroll_reference
        app.state.repository.save(
            resolved(), [acquisition().match.model_copy(update={"set_number": 19})], 20
        )
        root = "/api/players/test-owner/conversations"
        created = client.post(root, json={"filters": {"set_number": 19, "queue_id": 1100}}).json()
        result = send(client, f"{root}/{created['id']}", "Tem alguma comp boa de slow row no meta?")
        assert result["status"] == "success", result
        assert "custo 2 em 3 estrelas" in result["answer"]["answer"]
        assert result["citations"][0]["document_id"] == "reroll-cost-stars-levels"
        assert len(coach.calls) == 3 and len(result["tool_executions"]) == 3
        assert all(execution["context_chars"] <= 48000 for execution in result["executions"])
