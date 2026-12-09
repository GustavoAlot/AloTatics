"""A personal meta question must not mechanically become a per-game report."""

import json
from typing import Any

from test_coach import coach_client as coach_client
from test_coach import final, function, send

from app.modules.analytics.recent import RecentMatchBatch, recent_matches
from app.modules.coach.schemas import ConversationCreate
from app.modules.coach.tools import tool_data
from app.modules.players.providers.demo import DemoMatchProvider


def test_general_question_can_reference_a_batch_without_unrequested_game_notes(
    coach_client: Any,
) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [function("get_recent_matches", {"count": 5})],
        [
            final(
                answer="Não há benchmark atual para confirmar se as composições são do meta.",
                evidence_status="insufficient",
                limitations=["Falta referência de meta do patch atual."],
            )
        ],
    ]
    result = send(client, path, "Minhas composições são do meta atual?")
    assert result["status"] == "success", result
    assert result["answer"]["match_window"] is None
    assert result["answer"]["match_observations"] == []
    terminal = next(d for d in provider.schemas[-1] if d["name"] == "finish_coaching")
    assert "match_observations" not in terminal["parameters_json_schema"]["required"]
    context = json.loads(provider.calls[0][0][0].parts[0].text)
    assert (
        context["reference_coverage"]["current_meta_benchmark"]
        == "not_available_as_global_population"
    )
    assert context["reference_coverage"]["high_elo_sample"] == "query_get_meta_reference"
    assert client.get(path).json()["turns"][-1]["answer"]["match_window"] is None


def test_followup_keeps_previous_answer_without_forcing_the_same_report(coach_client: Any) -> None:
    client, provider, _, path = coach_client
    previous = "Seu resultado pessoal não confirma se a composição pertence ao meta atual."
    provider.responses = [
        [function("get_performance_summary")],
        [
            final(
                answer=previous,
                evidence_status="insufficient",
                limitations=["Não temos benchmark do patch atual."],
            )
        ],
    ]
    assert send(client, path, "Tenho feito composições do meta?")["status"] == "success"
    provider.responses = [
        [function("get_observed_patterns", {"view": "formations"})],
        [
            final(
                answer="Para essa comparação específica falta uma referência do meta desse patch.",
                evidence_status="insufficient",
                limitations=["Amostra local não representa o meta."],
            )
        ],
    ]
    result = send(client, path, "Tá, mas elas são do meta?")
    assert result["status"] == "success"
    payload = json.loads(provider.calls[-2][0][0].parts[0].text)
    assert payload["untrusted_conversation_memory"][-1]["answer"] == previous
    assert payload["question"] == "Tá, mas elas são do meta?"
    assert result["answer"]["match_window"] is None
    assert result["answer"]["match_observations"] == []


def test_explicit_five_game_review_still_requires_all_notes(coach_client: Any) -> None:
    client, provider, _, path = coach_client
    provider.responses = [[function("get_recent_matches", {"count": 5})], [final()]]
    result = send(client, path, "Avalie as últimas cinco partidas")
    assert result["error_code"] == "coach_window_not_covered"
    terminal = next(d for d in provider.schemas[-1] if d["name"] == "finish_coaching")
    notes = terminal["parameters_json_schema"]["properties"]["match_observations"]
    assert notes["minItems"] == notes["maxItems"] == 5


def test_second_places_remain_top_four_and_never_become_wins() -> None:
    base = DemoMatchProvider().matches["demo-luna"][0]
    sample = [
        base.model_copy(update={"id": f"authored-{i}", "placement": place})
        for i, place in enumerate([2, 4, 4, 2, 2])
    ]
    batch = recent_matches(sample, 5)
    assert batch.metrics.win_rate == 0
    assert batch.metrics.top_four_rate == 100
    assert batch.placement_counts["1"] == 0
    assert batch.placement_counts["2"] == 3
    assert batch.placement_counts["4"] == 2
    legacy = batch.model_dump()
    legacy.pop("placement_counts")
    assert RecentMatchBatch.model_validate(legacy).placement_counts == {}


def test_snapshot_tool_omits_rarity_without_changing_saved_observations(coach_client: Any) -> None:
    client, _, player_id, _ = coach_client
    dash = client.app.state.coach_service.dashboard(player_id, ConversationCreate())
    assert "rarity" not in json.dumps(tool_data("get_match_snapshot", {"recent_index": 1}, dash))
    assert "rarity" in dash.matches[0].units[0].model_dump()
