"""Owned notes and short editorial summaries; no remote scraping at runtime."""

import hashlib
import json
from pathlib import Path

from app.modules.knowledge.schemas import KnowledgeDocument

CHUNK_VERSION = "paragraph-v1"
CORPUS = Path(__file__).resolve().parents[2] / "data" / "knowledge.json"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def load_documents() -> list[KnowledgeDocument]:
    documents = [
        KnowledgeDocument.model_validate(d) for d in json.loads(CORPUS.read_text(encoding="utf-8"))
    ]
    if len(documents) > 30 or len({d.id for d in documents}) != len(documents):
        raise ValueError("Curated corpus must have unique IDs and at most 30 documents")
    return documents


def document_hash(document: KnowledgeDocument) -> str:
    return digest(document.model_dump_json())


def chunks(document: KnowledgeDocument) -> list[str]:
    # Paragraph boundaries, max 900 characters; 100-character overlap for long paragraphs.
    result: list[str] = []
    current = ""
    for paragraph in document.body.split("\n\n"):
        paragraph = paragraph.strip()
        while len(paragraph) > 900:
            if current:
                result.append(current)
                current = ""
            result.append(paragraph[:900])
            paragraph = paragraph[800:]
        if len(current) + len(paragraph) + 2 > 900:
            result.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}".strip()
    if current:
        result.append(current)
    return result
