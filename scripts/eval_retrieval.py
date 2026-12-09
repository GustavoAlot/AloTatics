"""Offline retrieval evaluation using recorded REAL Gemini vectors, not new model calls."""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Literal

from app.core.config import Settings
from app.infrastructure.database import Database, migrate
from app.modules.knowledge.corpus import CHUNK_VERSION, document_hash, load_documents
from app.modules.knowledge.ports import EmbeddedBatch
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.schemas import KnowledgeSearch
from app.modules.knowledge.service import KnowledgeService

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "apps/api/app/data/evals"


class RecordedEmbeddings:
    """Explicit replay fixture; this class is never used by the application runtime."""

    def __init__(self, fixture: dict[str, object]):
        self.fixture = fixture
        self.lookup: dict[str, list[float]] = {}
        for document in fixture["documents"]:
            self.lookup[document["text"]] = document["vector"]
        for query in fixture["queries"]:
            if query["vector"] is not None:
                self.lookup[query["query"]] = query["vector"]

    async def embed(
        self, texts: list[str], task: Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]
    ) -> EmbeddedBatch:
        return EmbeddedBatch([self.lookup[text] for text in texts])

    async def close(self) -> None:
        pass


async def evaluate() -> dict[str, object]:
    fixture = json.loads(
        (DATA / "retrieval-vectors-v2.json").read_text(encoding="utf-8")
    )
    documents = load_documents()
    extension = json.loads(
        (DATA / "retrieval-resilience-v1.json").read_text(encoding="utf-8")
    )
    recorded_ids = {row["document_id"] for row in fixture["documents"]}
    assert fixture["chunk_version"] == CHUNK_VERSION
    assert {d.id for d in documents} == recorded_ids | set(
        extension["reviewed_documents"]
    ), (
        "Corpus membership changed; review vector coverage or the explicit lexical extension."
    )
    for document_id, expected_hash in extension["reviewed_documents"].items():
        assert (
            document_hash(next(d for d in documents if d.id == document_id))
            == expected_hash
        )
    for recorded in fixture["documents"]:
        current = next(d for d in documents if d.id == recorded["document_id"])
        assert document_hash(current) == recorded["document_hash"], (
            "Corpus changed; explicitly recapture vectors before updating this eval."
        )
    config = Settings(
        _env_file=None,
        app_env="test",
        database_url="sqlite+pysqlite:///:memory:",
        enable_knowledge_embeddings=True,
        gemini_api_key="recorded-vector-replay",
        gemini_embedding_model=fixture["model"],
        embedding_dimensions=fixture["dimensions"],
    )
    db = Database(config.resolved_database_url)
    try:
        migrate(db.engine)
        service = KnowledgeService(
            KnowledgeRepository(db), RecordedEmbeddings(fixture), config
        )
        # Preserve the actual recorded semantic baseline. The new reviewed note
        # is evaluated separately with current lexical retrieval, never fake vectors.
        service.documents = [
            document for document in documents if document.id in recorded_ids
        ]
        await service.index()
        results = []
        semantic_cases = (
            json.loads((DATA / "retrieval-v2.json").read_text(encoding="utf-8"))
            + extension["semantic_cases"]
        )
        for case in semantic_cases + extension["lexical_cases"]:
            if case in extension["lexical_cases"]:
                service.documents = documents
                service.settings.enable_knowledge_embeddings = False
            query = KnowledgeSearch.model_validate(
                {key: case[key] for key in ("query", "category", "set_number", "patch")}
            )
            result = await service.search(query)
            found = [hit.document_id for hit in result.hits]
            passed = (
                any(doc in found for doc in case["expected"])
                if case["expected"]
                else (bool(case.get("forbidden")) or not found)
            )
            passed = passed and not any(
                doc in found for doc in case.get("forbidden", [])
            )
            passed = passed and (
                "method" not in case or result.method == case["method"]
            )
            passed = passed and (
                "query_cached" not in case
                or result.query_cached == case["query_cached"]
            )
            results.append(
                {
                    "id": case["id"],
                    "passed": passed,
                    "documents": found,
                    "method": result.method,
                }
            )
        return {
            "mode": "offline_recorded_semantic_baseline_and_current_lexical",
            "semantic_documents": len(recorded_ids),
            "current_documents": len(documents),
            "pending_semantic_documents": sorted(
                {d.id for d in documents} - recorded_ids
            ),
            "model": fixture["model"],
            "dimensions": fixture["dimensions"],
            "top_k": 3,
            "passed": sum(result["passed"] for result in results),
            "total": len(results),
            "results": results,
            "limitations": "Recorded real-vector semantic baseline plus explicit current-corpus lexical cases. Unembedded notes are not claimed as semantic coverage. Does not measure generated answer quality.",
        }
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = asyncio.run(evaluate())
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)
    raise SystemExit(0 if result["passed"] == result["total"] else 1)
