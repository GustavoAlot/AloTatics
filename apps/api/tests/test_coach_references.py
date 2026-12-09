import json
import logging
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from test_coach import coach_client as coach_client
from test_coach import final, function, send

from app.core.provenance import content_hash
from app.modules.generation.models import AIExecutionRow


def terminal(schema):
    return schema[-1]["parameters_json_schema"]["properties"]


def test_native_references_and_lineage_follow_each_actual_step(coach_client) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [function("get_performance_summary"), function("get_match_snapshot", {"recent_index": 1})],
        [final(evidence_ids=["tool.1", "tool.2"])],
    ]
    turn = send(client, path)
    assert turn["status"] == "success"
    initial, after_tools = map(terminal, provider.schemas)
    assert initial["evidence_ids"]["maxItems"] == 0
    assert initial["evidence_status"]["enum"] == ["insufficient"]
    assert after_tools["evidence_ids"]["items"]["enum"] == ["tool.1", "tool.2"]
    assert after_tools["source_ids"]["maxItems"] == 0
    database = client.app.state.coach_service.executions.database
    with database.sessions() as session:
        for index, execution in enumerate(turn["executions"]):
            manifest = session.get(AIExecutionRow, execution["id"]).input_manifest
            assert manifest["schema_hash"] == content_hash(provider.schemas[index])
            assert manifest["context_hash"] == content_hash(
                [
                    item.model_dump(mode="json", exclude_none=True)
                    for item in provider.calls[index][0]
                ]
            )


@pytest.mark.parametrize("cite_empty", [False, True])
def test_empty_retrieval_is_not_advertised_or_accepted_as_evidence(
    coach_client, cite_empty
) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [
            function("get_performance_summary"),
            function("search_knowledge", {"query": "geologia vulcanica granito sedimentar"}),
        ],
        [final(evidence_ids=["tool.2" if cite_empty else "tool.1"])],
    ]
    turn = send(client, path)
    assert not turn["tool_executions"][1]["result"]["data"]["hits"]
    final_schema = terminal(provider.schemas[-1])
    assert final_schema["evidence_ids"]["items"]["enum"] == ["tool.1"]
    assert final_schema["source_ids"]["maxItems"] == 0
    assert turn["status"] == ("failed" if cite_empty else "success")
    if cite_empty:
        assert turn["error_code"] == "coach_invalid_evidence"


def test_rejection_logs_only_server_owned_reason(coach_client, caplog) -> None:
    client, provider, _, path = coach_client
    provider.responses = [
        [function("get_performance_summary")],
        [final(answer="private-answer-marker", evidence_ids=["private-invalid-id-marker"])],
    ]
    with caplog.at_level(logging.INFO, logger="alotactics.events"):
        turn = send(client, path, "private-question-marker")
    assert turn["answer"] is None
    records = [
        json.loads(record.message)
        for record in caplog.records
        if record.name == "alotactics.events"
    ]
    rejection = next(record for record in records if record["event"] == "coach_evidence_rejected")
    assert rejection["reason"] == "unknown_or_empty_evidence"
    assert "private-" not in json.dumps(records)


def test_upstream_503_deadline_persists_and_blocks_new_calls_without_replay(coach_client) -> None:
    from app.core.errors import AppError

    client, provider, _, path = coach_client
    provider.failure = AppError(503, "ai_provider_unavailable", "Falha temporária (HTTP 503).", 30)
    first = send(client, path)
    assert first["status"] == "failed"
    assert first["error_code"] == "ai_provider_unavailable"
    assert first["retry_at"] is not None
    assert first["executions"][0]["status"] == "failed"
    assert client.get(path).json()["turns"][-1]["retry_at"] == first["retry_at"]
    assert 0 < (datetime.fromisoformat(first["retry_at"]) - datetime.now(UTC)).total_seconds() <= 30
    second = send(client, path)
    assert second["error_code"] == "ai_cooldown"
    assert second["executions"] == []
    assert len(provider.calls) == 1


def test_cooldown_deadline_is_saved_without_new_call_or_uuid_replay(coach_client) -> None:
    client, provider, _, path = coach_client
    client.app.state.settings.ai_min_interval_seconds = 15
    completed = send(client, path)
    assert completed["status"] == "success"
    deadline = datetime.fromisoformat(completed["retry_at"])
    assert 0 < (deadline - datetime.now(UTC)).total_seconds() <= 15
    body = {"request_id": str(uuid4()), "message": "Como está meu desempenho nesta amostra?"}
    blocked = client.post(f"{path}/messages", json=body).json()
    assert blocked["error_code"] == "ai_cooldown"
    assert "diagnóstico" not in blocked["error_message"]
    assert blocked["retry_at"] is not None
    assert blocked["executions"] == []
    repeated = client.post(f"{path}/messages", json=body).json()
    assert repeated["id"] == blocked["id"]
    assert repeated["retry_at"] == blocked["retry_at"]
    assert client.get(path).json()["turns"][-1]["retry_at"] == blocked["retry_at"]
    assert len(provider.calls) == 2
