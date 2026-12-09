import json
from unittest.mock import Mock

import pytest
from test_coach import coach_client as coach_client
from test_coach import final, function, send

from app.modules.analytics.recent import WINDOW_DATA_CHAR_LIMIT, recent_matches
from app.modules.coach.window import requested_window
from app.modules.generation.models import AIExecutionRow
from app.modules.players.providers.demo import DemoMatchProvider


def window_final(count=5, **updates):
    return final(
        match_observations=[
            {"recent_index": i, "observation": f"Observação controlada do quadro final {i}."}
            for i in range(1, count + 1)
        ],
        **updates,
    )


def test_exact_five_metrics_and_board_observations_without_snapshot_mutation() -> None:
    matches = [m.model_copy(deep=True) for m in DemoMatchProvider().matches["demo-luna"][:5]]
    for match, placement in zip(matches, [1, 5, 2, 8, 4], strict=True):
        match.placement = placement
    before = [m.model_dump() for m in matches]
    batch = recent_matches(matches, 5)
    assert batch.metrics.model_dump() == {
        "match_count": 5,
        "average_placement": 4.0,
        "top_four_rate": 60.0,
        "win_rate": 20.0,
    }
    assert [m.placement for m in batch.matches] == [1, 5, 2, 8, 4]
    assert batch.complete and batch.analyzed_count == 5
    assert [m.model_dump() for m in matches] == before
    assert "rarity" not in batch.model_dump_json()
    assert "character_id" not in batch.model_dump_json()


def test_large_window_drops_observations_with_counts_but_keeps_every_game() -> None:
    matches = [m.model_copy(deep=True) for m in DemoMatchProvider().matches["demo-luna"][:10]]
    for match in matches:
        unit = match.units[0]
        unit.character_id = "DA_" + "LongUnitName" * 6 + "13"
        unit.item_names = ["LongItemName" * 6] * 3
        match.units = [unit.model_copy(deep=True) for _ in range(12)]
    batch = recent_matches(matches, 10)
    assert len(json.dumps(batch.model_dump(), ensure_ascii=False)) <= WINDOW_DATA_CHAR_LIMIT
    assert len(batch.matches) == batch.metrics.match_count == 10
    assert all(len(board.units) + board.omitted_units == 12 for board in batch.matches)
    assert sum(board.omitted_units for board in batch.matches) > 40


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Avalie as últimas 5 partidas", 5),
        ("veja minhas cinco últimas partidas", 5),
        ("as ULTIMAS cinco partidas do Set 19", 5),
        ("Analise os últimos 2 jogos", 2),
        ("Analise os últimos dois jogos", 2),
        ("Avalie as 5 partidas mais recentes", 5),
        ("Avalie últimas 25 partidas", 25),
        ("Compare as últimas 5 partidas com as últimas 10 partidas", None),
        ("Não analise as últimas 5 partidas", None),
        ("Tenho 5 itens; explique a última partida", None),
        ("Últimas 0 partidas", None),
    ],
)
def test_conservative_explicit_window_selection(question, expected) -> None:
    request = requested_window(question, 20)
    if expected is None:
        assert request is None
    else:
        assert request.requested_count == expected
        assert request.limit == min(10, expected)


def test_all_tools_use_five_while_conversation_and_next_turn_keep_twenty(
    coach_client, monkeypatch
) -> None:
    client, provider, _, path = coach_client
    service = client.app.state.coach_service
    snapshot = Mock(wraps=service.snapshot)
    monkeypatch.setattr(service, "snapshot", snapshot)
    provider.responses = [
        [function("get_recent_matches", {"count": 5})],
        [function("get_performance_summary")],
        [window_final(evidence_ids=["tool.1", "tool.2"])],
    ]
    turn = send(client, path, "voce consegue avalair as ultimas 5 partidas?")
    assert turn["status"] == "success", turn
    assert snapshot.call_count == 1
    assert provider.allowed_tools[0] == ["get_recent_matches"]
    assert {d["name"] for d in provider.schemas[0]} == {d["name"] for d in provider.schemas[1]}
    batch = next(d for d in provider.schemas[0] if d["name"] == "get_recent_matches")
    assert batch["parameters_json_schema"]["properties"]["count"]["enum"] == [5]
    data = turn["tool_executions"][0]["result"]["data"]
    assert data["metrics"]["match_count"] == len(data["matches"]) == 5
    assert turn["tool_executions"][1]["result"]["data"]["metrics"]["match_count"] == 5
    assert turn["answer"]["match_window"]["analyzed_count"] == 5
    assert len(turn["answer"]["match_observations"]) == 5
    assert turn["tool_executions"][0]["result"]["scope"]["queue_id"] == 1100
    assert all(key not in json.dumps(data) for key in ["player_id", "puuid", "played_at"])
    payload = json.loads(provider.calls[0][0][0].parts[0].text)
    assert payload["scope"]["filters"]["limit"] == 5
    assert client.get(path).json()["conversation"]["filters"]["limit"] == 20
    with service.executions.database.sessions() as session:
        manifest = session.get(AIExecutionRow, turn["executions"][0]["id"]).input_manifest
        assert len(manifest["recent"]) == len(manifest["previous"]) == 5
    provider.calls.clear()
    provider.schemas.clear()
    provider.responses = [[function("get_performance_summary")], [final()]]
    next_turn = send(client, path)
    assert next_turn["status"] == "success"
    assert next_turn["tool_executions"][0]["result"]["data"]["metrics"]["match_count"] == 20


@pytest.mark.parametrize(
    "calls",
    [
        [function("get_performance_summary")],
        [function("get_match_snapshot", {"recent_index": 1})],
        [function("get_recent_matches", {"count": 3})],
        [function("get_recent_matches", {"count": 50})],
    ],
)
def test_cannot_substitute_global_metrics_one_game_or_wrong_count(coach_client, calls) -> None:
    client, provider, _, path = coach_client
    provider.responses = [calls, [final()]]
    turn = send(client, path, "Analise as últimas 5 partidas")
    assert turn["error_code"] == "coach_window_not_covered"
    assert turn["answer"] is None
    assert not turn["tool_executions"]


@pytest.mark.parametrize("available,grounded", [(0, False), (3, False), (3, True)])
def test_missing_games_are_explicit_and_cannot_claim_full_grounding(
    coach_client, monkeypatch, available, grounded
) -> None:
    client, provider, player_id, path = coach_client
    repository = client.app.state.coach_service.matches
    player, matches, synced, limit = repository.load(player_id)
    monkeypatch.setattr(repository, "load", lambda _: (player, matches[:available], synced, limit))
    provider.responses = [
        [function("get_recent_matches", {"count": 5})],
        [window_final(available, evidence_status="grounded" if grounded else "insufficient")],
    ]
    turn = send(client, path, "Avalie minhas últimas cinco partidas")
    if grounded:
        assert turn["error_code"] == "coach_window_not_covered"
    else:
        assert turn["status"] == "success", turn
        window = turn["answer"]["match_window"]
        assert window["requested_count"] == 5
        assert window["analyzed_count"] == available
        assert not window["complete"]


def test_request_over_cap_is_partial_and_preserves_original_count(coach_client) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [function("get_recent_matches", {"count": 10})],
        [window_final(10, evidence_status="insufficient")],
    ]
    turn = send(client, path, "Avalie as últimas 25 partidas")
    assert turn["status"] == "success", turn
    window = turn["answer"]["match_window"]
    assert window["requested_count"] == 25 and window["analyzed_count"] == 10
    assert not window["complete"]


def test_batch_reference_is_mandatory_even_if_summary_numbers_are_valid(coach_client) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [function("get_recent_matches", {"count": 5})],
        [function("get_performance_summary")],
        [window_final(evidence_ids=["tool.2"])],
    ]
    turn = send(client, path, "Avalie as últimas cinco partidas")
    assert turn["error_code"] == "coach_window_not_covered"


@pytest.mark.parametrize("indices", [[1], [1, 2, 3, 4, 4], [1, 2, 3, 4, 6]])
def test_missing_duplicate_or_outside_game_observations_are_rejected(coach_client, indices) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [function("get_recent_matches", {"count": 5})],
        [
            final(
                match_observations=[
                    {"recent_index": i, "observation": "Dado final."} for i in indices
                ]
            )
        ],
    ]
    turn = send(client, path, "Avalie as últimas 5 partidas")
    assert turn["error_code"] == "coach_window_not_covered"
    assert turn["answer"] is None
