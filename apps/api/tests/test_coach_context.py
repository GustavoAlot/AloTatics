"""Context is a request-size bound, not a reply quota. Keep current evidence intact."""

import json
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from google.genai import types
from test_coach import coach_client as coach_client
from test_coach import final, function, send
from test_recent_coach import window_final

from app.core.provenance import content_hash
from app.modules.coach.schemas import CoachTurn
from app.modules.coach.tools import declarations
from app.modules.generation.models import AIExecutionRow
from app.modules.knowledge.schemas import KnowledgeHit, SearchResult


def native_context(memory_chars: int = 900) -> tuple[list[types.Content], dict[str, Any]]:
    warnings = ["Final observations do not prove a cause. " * 30]
    initial = {
        "question": "keep-current-question",
        "limitations": warnings,
        "untrusted_conversation_memory": [{"question": "prior", "answer": "m" * memory_chars}],
    }
    result = {
        "limitations": warnings,
        "evidence_id": "tool.1",
        "data": {
            "metrics": {"match_count": 5, "win_rate": 20},
            "hits": [{"id": "owned-note", "text": "Keep this complete passage. " * 30}],
            "matches": [{"recent_index": i, "placement": i} for i in range(1, 6)],
        },
    }
    parts = [
        types.Part(
            function_call=types.FunctionCall(id="native-1", name="read"),
            thought_signature=b"opaque-native-fixture",
        )
    ]
    contents = [
        types.Content(role="user", parts=[types.Part.from_text(text=json.dumps(initial))]),
        types.Content(role="model", parts=parts),
        types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        id="native-1", name="read", response=result
                    )
                )
            ],
        ),
    ]
    return contents, result


def turn() -> CoachTurn:
    return CoachTurn(
        id="test",
        request_id=uuid4(),
        message="keep-current-question",
        status="running",
        created_at=datetime.now(UTC),
        history_turns_used=1,
    )


def test_duplicate_scope_compaction_preserves_memory_data_and_native_ids(coach_client: Any) -> None:
    client, _, _, _ = coach_client
    service = client.app.state.coach_service
    contents, original = native_context()
    before = deepcopy(original)
    model_before = contents[1].model_dump()
    schema = declarations()
    client.app.state.settings.coach_max_context_chars = (
        service.context_chars(contents, schema) - 500
    )
    draft = turn()
    packing = service.fit_context(contents, draft, schema)
    assert (
        service.context_chars(contents, schema) <= client.app.state.settings.coach_max_context_chars
    )
    assert packing["duplicate_limitations_omitted"] == 1
    assert draft.history_turns_used == 1
    assert original == before
    assert contents[1].model_dump() == model_before
    initial = json.loads(contents[0].parts[0].text)
    response = contents[2].parts[0].function_response
    assert initial["question"] == "keep-current-question"
    assert response.id == "native-1"
    assert response.response["data"] == before["data"]
    assert initial["limitations"] == before["limitations"]


def test_optional_memory_is_removed_only_when_duplicates_are_insufficient(
    coach_client: Any,
) -> None:
    client, _, _, _ = coach_client
    service = client.app.state.coach_service
    contents, original = native_context(memory_chars=3500)
    schema = declarations()
    client.app.state.settings.coach_max_context_chars = (
        service.context_chars(contents, schema) - 2500
    )
    draft = turn()
    packing = service.fit_context(contents, draft, schema)
    initial = json.loads(contents[0].parts[0].text)
    assert (
        service.context_chars(contents, schema) <= client.app.state.settings.coach_max_context_chars
    )
    assert packing["history_turns_used"] == 0 and packing["history_turns_omitted"] == 1
    assert initial["omitted_conversation_memory"] == 1
    assert initial["question"] == "keep-current-question"
    assert contents[2].parts[0].function_response.response["data"] == original["data"]


def test_irreducible_observations_are_not_cut_to_fake_a_fitting_context(coach_client: Any) -> None:
    client, _, _, _ = coach_client
    service = client.app.state.coach_service
    contents, original = native_context()
    contents[2].parts[0].function_response.response["data"]["large_observation"] = "x" * 20000
    client.app.state.settings.coach_max_context_chars = 16000
    service.fit_context(contents, turn(), declarations())
    assert service.context_chars(contents, declarations()) > 16000
    assert (
        contents[2].parts[0].function_response.response["data"]["large_observation"] == "x" * 20000
    )
    assert original["data"]["hits"][0]["id"] == "owned-note"


@pytest.mark.parametrize("packing_enabled", [False, True])
def test_recent_boards_then_retrieval_fit_without_more_quota_or_lost_sources(
    coach_client: Any, monkeypatch: pytest.MonkeyPatch, packing_enabled: bool
) -> None:
    client, provider, _, path = coach_client
    service = client.app.state.coach_service
    provider.responses = [
        [function("get_performance_summary")],
        [final(answer="Previously observed results. " * 30)],
    ]
    assert send(client, path, "Prior question")["status"] == "success"
    provider.calls.clear()
    provider.schemas.clear()
    original_snapshot = service.snapshot

    def snapshot(*args: Any, **kwargs: Any) -> Any:
        dashboard, scope = original_snapshot(*args, **kwargs)
        dashboard.limitations.append("Only final observations are available. " * 35)
        return dashboard, scope

    monkeypatch.setattr(service, "snapshot", snapshot)
    hits = [
        KnowledgeHit(
            id=f"owned-note-{i}",
            document_id="owned",
            title="Owned test note",
            source_url="/knowledge#owned",
            source_kind="authored",
            set_number=13,
            patch=None,
            text="Final boards cannot prove intermediate decisions. " * 14,
            similarity=None,
            content_hash=str(i) * 64,
            retrieval_method="lexical",
            lexical_score=1,
        )
        for i in range(1, 4)
    ]

    async def search(query: Any) -> SearchResult:
        assert query.set_number == 13
        return SearchResult(status="ok", hits=hits, model=None, dimensions=768, method="lexical")

    monkeypatch.setattr(service.knowledge, "search", search)
    if not packing_enabled:
        monkeypatch.setattr(service, "fit_context", lambda *args: {})
    provider.responses = [
        [function("get_recent_matches", {"count": 5})],
        [function("search_knowledge", {"query": "final board observations"})],
        [window_final(evidence_ids=["tool.1", "tool.2"], source_ids=["owned-note-1"])],
    ]
    result = send(client, path, "Compare os quadros observados")
    if not packing_enabled:
        assert result["error_code"] == "coach_context_limit", result
        assert len(provider.calls) == 2
        return
    assert result["status"] == "success", result
    assert len(provider.calls) == 3
    assert len(result["answer"]["match_observations"]) == 5
    assert len(result["tool_executions"][1]["result"]["data"]["hits"]) == 3
    assert result["citations"][0]["id"] == "owned-note-1"
    final_contents = provider.calls[-1][0]
    responses = [
        p.function_response for c in final_contents for p in c.parts or [] if p.function_response
    ]
    retrieval = next(r for r in responses if r.name == "search_knowledge")
    assert retrieval.response["data"]["hits"] == [h.model_dump(mode="json") for h in hits]
    assert all(execution["context_chars"] <= 24000 for execution in result["executions"])
    with client.app.state.database.sessions() as session:
        for index, execution in enumerate(result["executions"]):
            row = session.get(AIExecutionRow, execution["id"])
            assert row.input_manifest["context_hash"] == content_hash(
                [c.model_dump(mode="json", exclude_none=True) for c in provider.calls[index][0]]
            )
        assert row.input_manifest["coach_context"]["duplicate_limitations_omitted"] > 0
