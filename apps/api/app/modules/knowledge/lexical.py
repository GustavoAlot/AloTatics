"""Bounded word matching over reviewed current texts; never a semantic score."""

import math
import re
import unicodedata
from collections import Counter

from app.modules.knowledge.corpus import CHUNK_VERSION, chunks, digest, document_hash
from app.modules.knowledge.schemas import KnowledgeDocument, KnowledgeHit

LEXICAL_POLICY = "weighted-token-overlap-v1"
STOPWORDS = frozenset(
    [
        "a",
        "ao",
        "aos",
        "as",
        "ate",
        "com",
        "como",
        "da",
        "das",
        "de",
        "del",
        "do",
        "dos",
        "e",
        "em",
        "entre",
        "era",
        "essa",
        "esse",
        "esta",
        "este",
        "eu",
        "foi",
        "isso",
        "mais",
        "meu",
        "meus",
        "minha",
        "minhas",
        "na",
        "nas",
        "no",
        "nos",
        "o",
        "os",
        "ou",
        "para",
        "pela",
        "pelo",
        "por",
        "qual",
        "quais",
        "que",
        "se",
        "sem",
        "ser",
        "seu",
        "seus",
        "sua",
        "suas",
        "sobre",
        "tem",
        "ter",
        "um",
        "uma",
        "umas",
        "uns",
        "voce",
        "the",
        "and",
        "for",
        "with",
        "what",
        "how",
        "guide",
        "guia",
        "tft",
        "set",
        "explique",
        "explicacao",
        "favor",
        "relato",
        "descreve",
        "recorte",
        "partida",
        "partidas",
        "atual",
        "agora",
    ]
)


def tokens(text: str) -> set[str]:
    folded = "".join(
        c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c)
    )
    folded = re.sub(r"\bfast\s*([89])\b", r"fast\1", folded)
    return {
        token
        for token in re.findall(r"[a-z0-9]+", folded)
        if (len(token) >= 3 or token in {"ad", "ap"})
        and not token.isdigit()
        and token not in STOPWORDS
    }


def lexical_hits(query: str, documents: list[KnowledgeDocument], top_k: int) -> list[KnowledgeHit]:
    requested = tokens(query)
    if not requested:
        return []
    passages = [
        (document, text, tokens(document.title), tokens(text))
        for document in documents
        for text in chunks(document)
    ]
    frequency = Counter(token for _, _, title, body in passages for token in title | body)
    ranked: list[tuple[float, KnowledgeHit]] = []
    for document, text, title, body in passages:
        overlap = requested & (title | body)
        # One generic word in a long question is weak evidence. Rare title terms
        # (such as a champion name) and single-term queries remain useful.
        rare_title = any(frequency[word] <= 2 for word in requested & title)
        if not overlap or (len(overlap) < 2 and len(requested) > 1 and not rare_title):
            continue
        score = sum(
            (1 + math.log((len(passages) + 1) / (frequency[word] + 1)))
            * (2 if word in title else 1)
            for word in sorted(overlap)
        )
        ranked.append(
            (
                score,
                KnowledgeHit(
                    id=digest(
                        f"{LEXICAL_POLICY}:{CHUNK_VERSION}:{document.id}:{document_hash(document)}:{text}"
                    ),
                    document_id=document.id,
                    title=document.title,
                    source_url=document.source_url,
                    source_kind=document.source_kind,
                    set_number=document.set_number,
                    patch=document.patch,
                    text=text,
                    content_hash=digest(text),
                    similarity=None,
                    retrieval_method="lexical",
                    lexical_score=round(score, 6),
                ),
            )
        )
    ranked.sort(key=lambda item: (-item[0], item[1].id))
    return [hit for _, hit in ranked[:top_k]]
