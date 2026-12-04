"""Explicit live check: only owned public/demo knowledge queries, never player history."""

import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "apps/api/app/data/evals/retrieval-v1.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--capture-fixture",
        action="store_true",
        help="Explicitly update the recorded public-corpus vector fixture after successful live checks.",
    )
    args = parser.parse_args()
    from urllib.parse import urlsplit

    if urlsplit(args.api_url).hostname not in {"127.0.0.1", "localhost"}:
        parser.error("Use a local API")

    def post(path: str, data: dict[str, object] | None = None) -> dict[str, object]:
        request = Request(
            args.api_url + path,
            data=json.dumps(data or {}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=130) as response:
            return json.load(response)

    state = post("/api/knowledge/index")
    print(
        json.dumps(
            {
                "ready": state["ready"],
                "chunks": state["indexed_chunks"],
                "latest_embedding_execution": state["latest_execution"],
            }
        )
    )
    results = []
    for case in json.loads(DATASET.read_text(encoding="utf-8")):
        result = post(
            "/api/knowledge/search",
            {key: case[key] for key in ("query", "category", "set_number", "patch")},
        )
        hits = result["hits"]
        found = [hit["document_id"] for hit in hits]
        passed = (
            any(doc in found for doc in case["expected"])
            if case["expected"]
            else not found
        )
        results.append(
            {
                "id": case["id"],
                "passed": passed,
                "documents": found,
                "query_cached": result["query_cached"],
            }
        )
    output = {
        "mode": "live_curated_retrieval",
        "results": results,
        "passed": sum(r["passed"] for r in results),
        "total": len(results),
    }
    directory = ROOT / ".artifacts"
    directory.mkdir(exist_ok=True)
    (directory / "retrieval-live.json").write_text(
        json.dumps(output, indent=2), encoding="utf-8"
    )
    print(json.dumps(output))
    if args.capture_fixture:
        if output["passed"] != output["total"]:
            raise ValueError(
                "Fix failing retrieval cases before explicitly recapturing vectors"
            )
        capture_fixture(state)
    return 0 if output["passed"] == output["total"] else 1


def capture_fixture(state: dict[str, object]) -> None:
    from datetime import UTC, datetime

    from app.core.config import Settings
    from app.infrastructure.database import Database
    from app.modules.knowledge.corpus import (
        CHUNK_VERSION,
        digest,
        document_hash,
        load_documents,
    )
    from app.modules.knowledge.repository import KnowledgeRepository

    settings = Settings()
    if (
        state["model"] != settings.gemini_embedding_model
        or state["dimensions"] != settings.embedding_dimensions
    ):
        raise ValueError("The API and local capture configuration must match")
    db = Database(settings.resolved_database_url)
    try:
        repo = KnowledgeRepository(db)
        docs = load_documents()
        recorded = []
        for row in repo.active(docs, settings):
            doc = next(document for document in docs if document.id == row.document_id)
            recorded.append(
                {
                    "document_id": doc.id,
                    "document_hash": document_hash(doc),
                    "text": f"{doc.title}\n{row.text}",
                    "vector": list(row.embedding),
                }
            )
        queries = []
        for case in json.loads(DATASET.read_text(encoding="utf-8")):
            key = digest(
                f"retrieval-query-v1:{settings.gemini_embedding_model}:{settings.embedding_dimensions}:{case['query']}"
            )
            vector = repo.query_vector(key)
            if case["expected"] and vector is None:
                raise ValueError("Missing recorded public query embedding")
            queries.append(
                {"case_id": case["id"], "query": case["query"], "vector": vector}
            )
        fixture = {
            "provenance": "Explicit Gemini embedContent capture of owned/public corpus and fixed queries; no player data.",
            "captured_at": datetime.now(UTC).isoformat(),
            "model": settings.gemini_embedding_model,
            "dimensions": settings.embedding_dimensions,
            "chunk_version": CHUNK_VERSION,
            "documents": recorded,
            "queries": queries,
        }
        target = ROOT / "apps/api/app/data/evals/retrieval-vectors-v1.json"
        target.write_text(
            json.dumps(fixture, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        print(
            json.dumps(
                {
                    "fixture_captured": True,
                    "documents": len(recorded),
                    "queries": len(queries),
                }
            )
        )
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
