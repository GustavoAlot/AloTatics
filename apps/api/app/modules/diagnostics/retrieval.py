"""One server-owned, scoped knowledge query per uncached diagnostic request."""

import asyncio
from time import perf_counter

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.diagnostics.context import DiagnosisContext
from app.modules.diagnostics.schemas import DiagnosisRetrieval
from app.modules.knowledge.ports import KnowledgeRetriever
from app.modules.knowledge.schemas import KnowledgeSearch, SearchResult

POLICY_VERSION = "diagnostic-study-v2"
STUDY_QUERY = (
    "Como revisar quadros finais, estrelas, nível e distribuição de itens para estudar "
    "economia, slow roll e Fast 8 sem inventar decisões por rodada?"
)


async def retrieve_study(
    retriever: KnowledgeRetriever | None, context: DiagnosisContext, settings: Settings
) -> DiagnosisRetrieval:
    sample = next(e.data for e in context.evidence if e.id == "sample")
    patches = sample.get("patches", [])
    patch = str(patches[0]) if isinstance(patches, list) and len(patches) == 1 else None
    selected_set = sample.get("set")
    units = [name[:60] for name in context.query_units]
    query = STUDY_QUERY
    if units:
        query += " Unidades observadas nos quadros recentes: " + ", ".join(
            list(dict.fromkeys(units))[:3]
        )
    started = perf_counter()
    error_code = None
    result = SearchResult(
        status="unavailable", model=None, dimensions=settings.embedding_dimensions
    )
    if retriever is not None:
        try:
            async with asyncio.timeout(min(8.0, settings.ai_timeout_seconds)):
                result = await retriever.search(
                    KnowledgeSearch(
                        query=query,
                        set_number=selected_set if isinstance(selected_set, int) else None,
                        patch=patch,
                        top_k=3,
                    )
                )
                if (
                    len(result.hits) > 3
                    or any(
                        len(hit.text) > 900
                        or (hit.set_number is not None and hit.set_number != selected_set)
                        or (
                            hit.patch is not None
                            and (hit.patch != patch or hit.set_number != selected_set)
                        )
                        for hit in result.hits
                    )
                    or (result.status != "ok" and result.hits)
                ):
                    result = SearchResult(
                        status="unavailable", model=result.model, dimensions=result.dimensions
                    )
                    error_code = "knowledge_invalid_scope_or_size"
        except AppError as error:
            error_code = error.code
        except TimeoutError:
            error_code = "knowledge_timeout"
        except Exception:
            error_code = "knowledge_unavailable"
    return DiagnosisRetrieval(
        policy_version=POLICY_VERSION,
        signature=context.knowledge_signature,
        query=query,
        result=result,
        error_code=error_code,
        latency_ms=max(0, round((perf_counter() - started) * 1000)),
    )
