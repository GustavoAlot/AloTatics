import asyncio
import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from scripts.review_answer import attach_assessment, compare_reviews, prepare_review
from test_coaching_quality import Retriever, source
from test_diagnosis import FakeProvider, seed, settings

from app.main import create_app
from app.modules.diagnostics.context import with_retrieval
from app.modules.diagnostics.prompt import SYSTEM_INSTRUCTION
from app.modules.diagnostics.schemas import DiagnosisDraft, DiagnosisQuery, DiagnosisRetrieval
from app.modules.knowledge.schemas import KnowledgeSearch, SearchResult
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.schemas import ResolvedPlayer


def test_context_limits_preserve_whole_records_and_exact_lineage() -> None:
    app = create_app(settings(), ai_provider=FakeProvider())
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        context = app.state.diagnosis_service.context(player, DiagnosisQuery())
        overhead = len(json.dumps(DiagnosisDraft.model_json_schema()))
        cap = len(context.payload) + overhead + len(SYSTEM_INSTRUCTION) + 10
        config = settings().model_copy(update={"ai_max_context_chars": cap})
        text = "Orientação de estudo. " * 40
        hits = [
            source().model_copy(update={"id": f"source-{index}", "text": text})
            for index in range(3)
        ]
        retrieval = DiagnosisRetrieval(
            signature="fixed",
            query="Revisão",
            result=SearchResult(status="ok", model="controlled", dimensions=128, hits=hits),
        )
        bounded = with_retrieval(context, retrieval, config)
        payload = json.loads(bounded.payload)
        assert len(bounded.payload) + overhead + len(SYSTEM_INSTRUCTION) <= cap
        assert payload.get("omitted_recent_boards", 0) or payload.get("omitted_knowledge_hits", 0)
        assert all(hit["text"] == text for hit in payload["knowledge"]["hits"])
        assert retrieval.included_source_ids == [h["id"] for h in payload["knowledge"]["hits"]]
        assert bounded.manifest["recent"] == context.manifest["recent"]
        assert len(retrieval.result.hits) == 3


def test_quota_rejection_does_not_spend_retrieval_requests() -> None:
    provider, retriever = FakeProvider(), Retriever()
    app = create_app(settings(ai_max_calls_per_24h=1), ai_provider=provider)
    app.state.diagnosis_service.knowledge = retriever
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1)) as client:
        player = seed(client)
        path = f"/api/players/{player}/diagnosis"
        assert client.post(path, json={}).status_code == 200
        assert client.post(path, json={"refresh": True}).status_code == 429
        assert len(provider.calls) == len(retriever.calls) == 1


def test_cancelled_retrieval_keeps_reservation_without_calling_model() -> None:
    async def run() -> None:
        entered = asyncio.Event()

        class DelayedRetriever(Retriever):
            async def search(self, query: KnowledgeSearch) -> SearchResult:
                entered.set()
                await asyncio.Event().wait()
                raise AssertionError("unreachable")

        provider = FakeProvider()
        app = create_app(settings(), ai_provider=provider)
        app.state.diagnosis_service.knowledge = DelayedRetriever()
        async with app.router.lifespan_context(app):
            demo = DemoMatchProvider()
            profile = demo.players[0]
            app.state.repository.save(
                ResolvedPlayer(profile=profile, puuid="owned-demo"), demo.matches[profile.id], 20
            )
            task = asyncio.create_task(
                app.state.diagnosis_service.generate(profile.id, DiagnosisQuery())
            )
            await asyncio.wait_for(entered.wait(), timeout=2)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            state = app.state.diagnosis_service.state(profile.id, DiagnosisQuery())
            assert state.latest_execution.status == "failed"
            assert state.latest_execution.error_code == "ai_interrupted"
            assert state.report is None and provider.calls == []

    asyncio.run(run())


def test_answer_review_has_no_automatic_semantic_ratings_and_binds_answer() -> None:
    payload = {
        "answer": {
            "answer": "Slow roll preserva uma reserva para juros.",
            "evidence_status": "grounded",
            "evidence_ids": ["tool.1"],
            "suggested_exercise": "",
            "limitations": ["O guia não confirma o patch atual."],
            "source_ids": ["known"],
        },
        "citations": [{"id": "known"}],
    }
    prepared = prepare_review("slow-roll-concept", payload)
    assert prepared["status"] == "pending_manual_review"
    assert prepared["mechanical_checks"]["citation_ids_resolve"]
    assert all(
        item["rating"] is None for item in prepared["assessment_template"]["rubric"].values()
    )
    assert "answer" not in prepared
    assessment = prepared["assessment_template"]
    assessment.update({"reviewer": "controlled test", "reviewed_at": datetime.now(UTC).isoformat()})
    for criterion in assessment["rubric"].values():
        criterion.update(
            {"rating": "partial", "rationale": "Controlled annotation for this test only."}
        )
    recorded = attach_assessment(prepared, assessment)
    assert recorded["status"] == "explicit_review_recorded"
    assert compare_reviews(recorded, recorded)["same_context"]
    with pytest.raises(ValueError):
        compare_reviews(prepared, recorded)
    assessment["answer_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        attach_assessment(prepared, assessment)
