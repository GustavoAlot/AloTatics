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
        (DATA / "retrieval-vectors-v1.json").read_text(encoding="utf-8")
    )
    documents = load_documents()
    assert fixture["chunk_version"] == CHUNK_VERSION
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
        await service.index()
        results = []
        for case in json.loads(
            (DATA / "retrieval-v1.json").read_text(encoding="utf-8")
        ):
            query = KnowledgeSearch.model_validate(
                {key: case[key] for key in ("query", "category", "set_number", "patch")}
            )
            result = await service.search(query)
            found = [hit.document_id for hit in result.hits]
            passed = (
                any(doc in found for doc in case["expected"])
                if case["expected"]
                else not found
            )
            results.append({"id": case["id"], "passed": passed, "documents": found})
        return {
            "mode": "offline_recorded_gemini_vectors",
            "model": fixture["model"],
            "dimensions": fixture["dimensions"],
            "top_k": 3,
            "passed": sum(result["passed"] for result in results),
            "total": len(results),
            "results": results,
            "limitations": "Five positive retrieval cases and three scope exclusions on a five-document corpus; not a broad retrieval or answer-quality benchmark.",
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
