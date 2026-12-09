import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_coach import FakeCoach, final, function, send
from test_diagnosis import FakeProvider, seed, settings, valid_payload

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.main import create_app
from app.modules.analytics.observations import board_statistics
from app.modules.analytics.study import exercise_requested, study_catalog
from app.modules.generation.models import AIExecutionRow
from app.modules.generation.ports import Generation
from app.modules.generation.schemas import TokenUsage
from app.modules.knowledge.schemas import KnowledgeHit, KnowledgeSearch, SearchResult
from app.modules.players.providers.demo import DemoMatchProvider


def source(**updates: Any) -> KnowledgeHit:
    return KnowledgeHit(
        id="owned-study",
        document_id="owned-study",
        title="Revisão de itens observados",
        source_url="/knowledge#document-owned-study",
        source_kind="authored",
        set_number=None,
        patch=None,
        text=(
            "Compare os itens registrados e as estrelas dos quadros finais, "
            "sem reconstruir as rodadas."
        ),
        similarity=0.8,
        content_hash="owned-study-hash",
        **updates,
    )


class Retriever:
    """Controlled retrieval contract; no embedding or semantic-quality claim."""

    def __init__(self) -> None:
        self.calls: list[KnowledgeSearch] = []
        self.version = "owned-corpus-v1"
        self.failure: Exception | None = None
        self.hit = source()

    def signature(self) -> str:
        return self.version

    async def search(self, query: KnowledgeSearch) -> SearchResult:
        self.calls.append(query)
        if self.failure:
            raise self.failure
        return SearchResult(status="ok", model="controlled", dimensions=128, hits=[self.hit])


def test_rich_diagnostic_rag_cache_and_private_lineage() -> None:
    provider, retriever = FakeProvider(), Retriever()
    payload = valid_payload()
    payload["recommendations"][0]["source_ids"] = [retriever.hit.id]
    provider.response = Generation(json.dumps(payload), TokenUsage(), "controlled", "STOP")
    app = create_app(settings(), ai_provider=provider)
    app.state.diagnosis_service.knowledge = retriever
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        path = f"/api/players/{player}/diagnosis"
        assert client.get(path).status_code == 200 and retriever.calls == []
        response = client.post(path, json={})
        assert response.status_code == 200, response.text
        report = response.json()["report"]
        model_input = json.loads(provider.calls[0])
        boards = [e for e in model_input["evidence"] if e["id"].startswith("recent.")]
        assert boards and boards[0]["data"]["units"]
        unit = boards[0]["data"]["units"][0]
        assert {"character_id", "stars", "item_names", "item_ids"} <= unit.keys()
        assert "rarity" not in unit
        assert model_input["knowledge"]["hits"][0]["id"] == retriever.hit.id
        assert "source_url" not in model_input["knowledge"]["hits"][0]
        assert report["citations"][0]["source_url"] == retriever.hit.source_url
        assert report["retrieval"]["included_source_ids"] == [retriever.hit.id]
        assert retriever.calls[0].set_number == 13 and retriever.calls[0].patch is None
        assert len(retriever.calls[0].query) <= 500
        assert player not in retriever.calls[0].query
        assert report["diagnosis"]["training_plan"][0]["exercise_id"] == "inspect_final_board"
        with app.state.database.sessions() as session:
            row = session.get(AIExecutionRow, report["execution"]["id"])
            assert row.input_manifest["context_hash"] == content_hash(provider.calls[0])
            assert row.input_manifest["retrieval"]["result"]["hits"][0]["id"] == retriever.hit.id
        assert client.post(path, json={}).json()["cached"]
        assert len(provider.calls) == len(retriever.calls) == 1
        retriever.version = "owned-corpus-v2"
        assert client.get(path).json()["stale"] and len(retriever.calls) == 1
        assert client.post(path, json={}).status_code == 200
        assert len(retriever.calls) == len(provider.calls) == 2


@pytest.mark.parametrize(
    "failure", [AppError(429, "embedding_budget", "Unavailable"), TimeoutError()]
)
def test_missing_knowledge_does_not_invent_sources_or_disable_metrics(failure: Exception) -> None:
    provider, retriever = FakeProvider(), Retriever()
    retriever.failure = failure
    app = create_app(settings(), ai_provider=provider)
    app.state.diagnosis_service.knowledge = retriever
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        report = client.post(f"/api/players/{player}/diagnosis", json={}).json()["report"]
        assert report["citations"] == [] and report["retrieval"]["result"]["hits"] == []
        assert report["retrieval"]["error_code"]
        assert json.loads(provider.calls[0])["knowledge"]["status"] == "unavailable"
        assert len(provider.calls) == 1


def test_incompatible_retriever_scope_is_rejected_before_model_context() -> None:
    provider, retriever = FakeProvider(), Retriever()
    retriever.hit = retriever.hit.model_copy(update={"set_number": 19})
    app = create_app(settings(), ai_provider=provider)
    app.state.diagnosis_service.knowledge = retriever
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        report = client.post(f"/api/players/{player}/diagnosis", json={}).json()["report"]
        assert report["retrieval"]["error_code"] == "knowledge_invalid_scope_or_size"
        assert report["citations"] == []


@pytest.mark.parametrize("kind", ["source", "free_exercise", "unknown_exercise"])
def test_invalid_guidance_preserves_last_valid_report(kind: str) -> None:
    provider, retriever = FakeProvider(), Retriever()
    app = create_app(settings(), ai_provider=provider)
    app.state.diagnosis_service.knowledge = retriever
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        path = f"/api/players/{player}/diagnosis"
        previous = client.post(path, json={}).json()["report"]
        invalid = valid_payload()
        if kind == "source":
            invalid["recommendations"][0]["source_ids"] = ["invented"]
        elif kind == "free_exercise":
            invalid["training_plan"] = [
                {"exercise_id": "inspect_final_board", "exercise": "Reveja seu ouro em 3-2."}
            ]
        else:
            invalid["training_plan"] = [{"exercise_id": "review_gold_round_3"}]
        provider.response = Generation(json.dumps(invalid), TokenUsage(), "controlled", "STOP")
        assert client.post(path, json={"refresh": True}).status_code == 502
        assert client.get(path).json()["report"]["id"] == previous["id"]


@pytest.mark.parametrize("requested", [False, True])
def test_coach_exercises_are_selected_from_actual_server_catalog(requested: bool) -> None:
    coach = FakeCoach(
        [
            [function("get_performance_summary")],
            [final(exercise_id="compare_final_boards")],
        ]
    )
    app = create_app(settings(), coach_provider=coach)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        root = f"/api/players/{player}/conversations"
        conversation = client.post(root, json={}).json()
        turn = send(
            client,
            f"{root}/{conversation['id']}",
            "Quero um exercício de revisão."
            if requested
            else "Explique meu resultado, sem exercício.",
        )
        final_schema = coach.schemas[-1][-1]["parameters_json_schema"]
        assert ("exercise_id" in final_schema["properties"]) is requested
        if requested:
            assert turn["status"] == "success"
            assert turn["answer"]["exercise_id"] == "compare_final_boards"
            matches = DemoMatchProvider().matches[player]
            recipe = next(
                e for e in study_catalog(matches) if e.exercise_id == "compare_final_boards"
            )
            assert turn["answer"]["suggested_exercise"] == recipe.exercise
        else:
            assert turn["error_code"] == "ai_invalid_exercise"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Explique slow roll", False),
        ("Um exercício, por favor", True),
        ("Sem exercícios", False),
        ("Não quero um plano de estudo", False),
        ("Como posso praticar?", True),
    ],
)
def test_exercise_intent_gate(text: str, expected: bool) -> None:
    assert exercise_requested(text) is expected


def test_native_exercise_choices_exclude_unavailable_comparison() -> None:
    from app.modules.coach.tools import declarations

    match = DemoMatchProvider().matches["demo-luna"][0]
    schema = declarations(study_catalog([match]))[-1]["parameters_json_schema"]
    choices = schema["properties"]["exercise_id"]["anyOf"][0]["enum"]
    assert "inspect_final_board" in choices
    assert "review_sample" in choices
    assert "compare_final_boards" not in choices
    assert schema["additionalProperties"] is False


def test_item_counts_do_not_double_identifiers_or_infer_costs() -> None:
    match = DemoMatchProvider().matches["demo-luna"][0].model_copy(deep=True)
    unit = match.units[0]
    unit.item_ids, unit.item_names, unit.rarity = [1, 2], ["A", "B"], 99
    match.units = [unit]
    observations = board_statistics([match])
    assert observations["equipped_item_records"] == 2
    assert observations["recorded_units"] == 1
    assert "cost" not in observations and "rarity" not in observations
