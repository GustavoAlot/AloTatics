"""Conservative equivalence for the persisted embedding-query cache."""

import unicodedata

from app.modules.knowledge.corpus import digest

QUERY_POLICY = "nfc-case-whitespace-v2"


def normalize_query(query: str) -> str:
    # Keep accents, punctuation, numbers and word order: these may change intent.
    return " ".join(unicodedata.normalize("NFC", query).split()).casefold()


def query_cache_key(query: str, model: str, dimensions: int) -> str:
    return digest(f"retrieval-query:{QUERY_POLICY}:{model}:{dimensions}:{normalize_query(query)}")


def legacy_query_cache_key(query: str, model: str, dimensions: int) -> str:
    return digest(f"retrieval-query-v1:{model}:{dimensions}:{query}")
