"""Owned cohorts exercise the MVP's strategic data contracts, without live LLM claims."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from scripts.build_game_identity import build
from test_coach import FakeCoach, final, function, send
from test_diagnosis import settings
from test_meta_reference import reference as reference
from test_observed_patterns import acquisition, resolved

from app.main import create_app
from app.modules.meta.schemas import CollectionRequest, MetaQuery
from app.modules.players.catalog import (
    IDENTITY_PATH,
    display_name,
    reviewed_unit_reference,
    unit_reference,
)
from app.modules.players.identifiers import name_key
from app.modules.players.item_roles import infer_roles, item_category
from app.modules.players.schemas import Trait, Unit


@pytest.fixture
def semantic_reference(reference):
    _, service, provider = reference
    for game in provider.data.values():
        game.set_number = 19
        game.patch = "TFT Unreal Version ?.?.?.?"
        for board in game.boards:
            board.units = [
                Unit(
                    character_id="DA_19_Ahri",
                    tier=2,
                    item_names=[
                        "DA_BlueBuff",
                        "DA_JeweledGauntlet",
                        "DA_RabadonsDeathcap",
                    ],
                ),
                Unit(character_id="DA_Kaisa19", tier=2, item_names=["DA_KrakensFury"]),
                Unit(
                    character_id="DA_Neeko19",
                    tier=2,
                    item_names=[
                        "DA_WarmogsArmor",
                        "DA_BrambleVest",
                        "DA_DragonsClaw",
                    ],
                ),
            ]
            board.units.append(Unit(character_id="DA_Jinx19", tier=1))
            board.traits = [Trait(name="DA_KDA19", num_units=5, tier_current=2)]

    async def collect():
        await service.start(CollectionRequest(target_games=10, seed_count=2, set_number=19))
        await service.task

    asyncio.run(collect())
    return service


def test_backend_names_match_reviewed_source_hashed_catalogs():
    assert json.loads(IDENTITY_PATH.read_text(encoding="utf-8")) == build()
    assert display_name("item", "DA_KrakensFury", 19, None) == "Fúria do Cráquem"
    assert display_name("item", "DA_GiantSlayer", 19, None) == "Mata-Gigantes"
    assert display_name("item", "DA_KrakensFury", 13, "14.24") != "Fúria do Cráquem"
    assert name_key("R&B") == name_key("R B") == "rb"


def test_static_cost_fallback_requires_unknown_patch_and_same_set():
    assert unit_reference(19, "unknown", "DA_19_Ahri") is None
    reviewed = reviewed_unit_reference(19, "unknown", "DA_19_Ahri")
    assert reviewed.cost == 4 and reviewed.source_version == "16.23.1"
    assert reviewed_unit_reference(19, "99.99", "DA_19_Ahri") is None
    assert reviewed_unit_reference(13, "unknown", "DA_19_Ahri") is None


def test_roles_preserve_ties_and_ignore_unknown_items_without_id_order_bias():
    a = Unit(character_id="DA_19_Ahri", tier=1, item_names=["DA_BlueBuff"])
    b = Unit(character_id="DA_Kaisa19", tier=3, item_names=["DA_KrakensFury"])
    unknown = Unit(character_id="DA_Unknown", tier=4, item_names=["new"] * 3)
    for units in ([a, b, unknown], [unknown, b, a]):
        roles = infer_roles(units, 19)
        assert {(unit.character_id, role, tied) for unit, role, tied in roles} == {
            (a.character_id, "primary_carry", True),
            (b.character_id, "primary_carry", True),
        }
    assert infer_roles([unknown], 19) == []
    assert infer_roles([a, b], 13) == []
    assert item_category("DA_KrakensFury_Radiant", 19) == "damage"
    assert item_category("DA_Artifact_New", 19) == "unknown"


@pytest.mark.parametrize(
    "role,character",
    [
        ("primary_carry", "DA_19_Ahri"),
        ("secondary_carry", "DA_Kaisa19"),
        ("tank", "DA_Neeko19"),
    ],
)
def test_equipment_candidates_have_real_outcomes_and_exact_context(
    semantic_reference, role, character
):
    service = semantic_reference
    core = service.report(19, None, MetaQuery()).groups[0]
    for view in ("champion_roles", "composition_roles"):
        query = MetaQuery(
            view=view,
            role=role,
            **({"composition_key": core.key} if view == "composition_roles" else {}),
        )
        report = service.report(19, None, query)
        assert len(report.groups) == 1
        group = report.groups[0]
        assert group.character_id == character
        assert group.outcome.board_count == 80 and group.outcome.average_placement == 4.5
        assert group.statistics.contributing_games == 10
        if view == "composition_roles":
            assert group.context_board_count == 80 and group.context_presence_rate == 100
    assert core.character_id == "DA_19_Ahri"  # Anchor rule remains approximate v1.


def test_cost_four_question_uses_itemized_candidates_and_labeled_cost_scope(semantic_reference):
    report = semantic_reference.report(
        19,
        None,
        MetaQuery(
            view="champion_roles",
            role="primary_carry",
            cost=4,
            sort="average_placement",
        ),
    )
    assert report.metadata.cost_status == "available"
    assert report.metadata.cost_scope == "reviewed_same_set"
    assert not report.sample.patch_known
    assert report.groups[0].label == "Ahri" and report.groups[0].cost == 4


def test_build_labels_balance_and_trait_alias_remain_scoped(semantic_reference):
    service = semantic_reference
    builds = service.report(19, None, MetaQuery(view="builds", character_id="kai'sa"))
    assert builds.groups[0].item_names == ["DA_KrakensFury"]
    assert builds.groups[0].item_labels == ["Fúria do Cráquem"]
    assert builds.groups[0].item_categories == ["damage"]
    balance = service.report(19, None, MetaQuery(view="composition_balance", trait_name="K/DA"))
    assert balance.status == "ok" and balance.groups[0].equipment_balance == "balanced"
    assert balance.groups[0].outcome.board_count == 80
    assert (
        service.report(19, None, MetaQuery(view="composition_roles", trait_name="Unseen")).groups
        == []
    )
    payload = service.tool_report(19, None, MetaQuery(view="composition_roles", role="tank"))
    assert payload["groups"] and len(json.dumps(payload, ensure_ascii=False)) < 4500


@pytest.mark.parametrize(
    "args",
    [
        {"view": "compositions", "stars": 2},
        {"view": "compositions", "cost": 4},
        {"view": "champion_roles", "stars": 2},
        {"view": "builds", "role": "tank"},
        {"view": "composition_balance", "character_id": "ahri"},
    ],
)
def test_unsupported_filters_explain_error_instead_of_silently_empty_result(args):
    with pytest.raises(ValidationError):
        MetaQuery(**args)


@pytest.mark.parametrize("case", ["performance", "cost", "cost_fallback"])
def test_native_coach_persists_scope_and_server_rendered_numeric_fact(semantic_reference, case):
    meta = semantic_reference
    query = (
        {"view": "champion_roles", "role": "primary_carry", "cost": 4, "sort": "average_placement"}
        if case == "performance"
        else {"view": "champions", "character_id": "jinx", "min_samples": 1}
    )
    model_answer = (
        "Ahri é candidata pelos itens: média {{m1g1.average_placement}}."
        if case == "performance"
        else "Sim, Jinx custa {{m1g1.cost}} de ouro."
        if case == "cost"
        else "Texto rejeitado {{m9g1.cost}}."
    )
    coach = FakeCoach(
        [
            [function("get_meta_reference", query)],
            [final(answer=model_answer)],
        ]
    )
    app = create_app(
        settings(enable_riot_integration=True, riot_api_key="owned-test-key"), coach_provider=coach
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        app.state.coach_service.meta = meta
        imported = acquisition().match.model_copy(update={"set_number": 19})
        app.state.repository.save(resolved(), [imported], 20)
        created = client.post(
            "/api/players/test-owner/conversations",
            json={
                "filters": {"limit": 10, "set_number": 19, "queue_id": 1100},
            },
        ).json()
        path = f"/api/players/test-owner/conversations/{created['id']}"
        result = send(
            client,
            path,
            "Qual carry de custo 4 está melhor na amostra?"
            if case == "performance"
            else "a jinx é um custo 4?",
        )
        assert result["status"] == "success", result
        answer = result["answer"]
        if case == "performance":
            assert "4,50" in answer["answer"]
            assert answer["numeric_claims"][0]["metric"] == "average_placement"
            assert result["tool_executions"][0]["arguments"]["role"] == "primary_carry"
        else:
            cost_claim = next(
                claim for claim in answer["numeric_claims"] if claim["metric"] == "cost"
            )
            assert cost_claim["value"] == 4.0
            if case == "cost":
                assert answer["answer"] == "Sim, Jinx custa 4 de ouro."
                assert answer["answer_origin"] == "model"
                assert result["numeric_fallback_reason"] is None
            else:
                assert "Jinx (custo 4 de ouro)" in answer["answer"]
                assert "Texto rejeitado" not in answer["answer"]
                assert answer["answer_origin"] == "verified_reference"
        assert len(coach.calls) == 2
        assert result["executions"][0]["prompt_version"] == "3.11.0"
        assert client.get(path).json()["turns"][-1]["answer"] == result["answer"]
