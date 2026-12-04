"""Closed, read-only tool registry. Profile/filter scope is server-owned."""

import asyncio
import json
from time import perf_counter
from typing import TYPE_CHECKING, Any, Literal

from pydantic import Field, ValidationError
from starlette.concurrency import run_in_threadpool

from app.core.schemas import StrictModel
from app.modules.analytics.schemas import Dashboard
from app.modules.coach.schemas import CoachAnswer, ToolExecution
from app.modules.knowledge.schemas import KnowledgeSearch

if TYPE_CHECKING:
    from app.modules.knowledge.service import KnowledgeService


class EmptyArguments(StrictModel):
    pass


class GroupArguments(StrictModel):
    max_groups: int = Field(default=6, ge=1, le=6, strict=True)


class MatchArguments(StrictModel):
    recent_index: int = Field(ge=1, le=50, strict=True)


class SearchArguments(StrictModel):
    query: str = Field(min_length=3, max_length=500)
    category: Literal["methodology", "patch"] = "methodology"


TOOLS: dict[str, tuple[type[StrictModel], str]] = {
    "search_knowledge": (
        SearchArguments,
        "Busca semântica na pequena base curada. "
        "Use para métodos de estudo e conhecimento documentado. O backend fixa set/patch. "
        "Retorna trechos com id de fonte, URL e escopo; pode não haver evidência.",
    ),
    "get_performance_summary": (EmptyArguments, "Métricas calculadas da amostra filtrada salva."),
    "get_composition_groups": (
        GroupArguments,
        "Grupos por trait dominante, set, patch e fila; não são arquétipos completos.",
    ),
    "compare_periods": (
        EmptyArguments,
        "Duas janelas consecutivas, com amostras e deltas calculados.",
    ),
    "get_match_snapshot": (
        MatchArguments,
        "Quadro FINAL de uma partida da amostra; índice 1 é a mais recente. "
        "Não contém rerolls, posicionamento nem economia por rodada.",
    ),
}


def declarations() -> list[dict[str, Any]]:
    return [
        {
            "name": name,
            "description": description,
            "parameters_json_schema": arguments.model_json_schema(),
        }
        for name, (arguments, description) in TOOLS.items()
    ] + [
        {
            "name": "finish_coaching",
            "description": "Finaliza a resposta usando evidências deste turno.",
            "parameters_json_schema": CoachAnswer.model_json_schema(),
        }
    ]


def tool_data(name: str, arguments: dict[str, int], dashboard: Dashboard) -> dict[str, object]:
    if name == "get_performance_summary":
        return {
            "metrics": dashboard.metrics.model_dump(mode="json"),
            "patches": [p.model_dump(mode="json") for p in dashboard.patches[:6]],
        }
    if name == "get_composition_groups":
        return {
            "groups": [
                g.model_dump(mode="json")
                for g in dashboard.compositions[: arguments.get("max_groups", 6)]
            ],
            "total_groups": len(dashboard.compositions),
        }
    if name == "compare_periods":
        return dashboard.comparison.model_dump(mode="json")
    if name == "get_match_snapshot":
        index = arguments["recent_index"]
        if index > len(dashboard.matches):
            return {"available": False, "reason": "Nenhuma partida nesse índice após os filtros."}
        match = dashboard.matches[index - 1]
        return {
            "available": True,
            "recent_index": index,
            "placement": match.placement,
            "level": match.level,
            "patch": match.patch,
            "set": match.set_number,
            "units": [u.model_dump(mode="json") for u in match.units[:12]],
            "traits": [t.model_dump(mode="json") for t in match.traits[:12]],
        }
    raise ValueError("Tool not in registry")


async def execute_tool(
    name: str,
    arguments: dict[str, Any],
    dashboard: Dashboard,
    evidence_id: str,
    timeout_seconds: float,
    knowledge: "KnowledgeService | None" = None,
    set_number: int | None = None,
    patch: str | None = None,
) -> ToolExecution:
    started = perf_counter()
    safe_args: dict[str, int | str] = {}
    error: str | None = None
    result: dict[str, object] = {}
    if name not in TOOLS:
        error = "tool_not_allowed"
    else:
        try:
            validated = TOOLS[name][0].model_validate(arguments)
            safe_args = validated.model_dump()
            async with asyncio.timeout(timeout_seconds):
                if name == "search_knowledge":
                    if knowledge is None:
                        raise RuntimeError("Knowledge service not configured")
                    search = await knowledge.search(
                        KnowledgeSearch(
                            query=str(safe_args["query"]),
                            category=validated.category
                            if isinstance(validated, SearchArguments)
                            else None,
                            set_number=set_number,
                            patch=patch,
                        )
                    )
                    data = search.model_dump(mode="json")
                else:
                    data = await run_in_threadpool(
                        tool_data, name, validated.model_dump(), dashboard
                    )
            result = {
                "evidence_id": evidence_id,
                "scope": {
                    "source": dashboard.player.source,
                    "set": dashboard.matches[0].set_number if dashboard.matches else None,
                    "queue_id": dashboard.matches[0].queue_id if dashboard.matches else None,
                    "match_count": dashboard.metrics.match_count,
                },
                "data": data,
                "limitations": dashboard.limitations,
            }
            if len(json.dumps(result, ensure_ascii=False)) > 9000:
                error = "tool_result_too_large"
                result = {}
        except ValidationError:
            error = "tool_invalid_arguments"
        except TimeoutError:
            error = "tool_timeout"
        except Exception:
            error = "tool_failed"
    if error:
        result = {
            "error": error,
            "message": "Consulta indisponível; não invente os dados ausentes.",
        }
    return ToolExecution(
        id=evidence_id,
        name=name if name in TOOLS else "unrecognized_tool",
        arguments=safe_args,
        status="error" if error else "success",
        error_code=error,
        latency_ms=max(0, round((perf_counter() - started) * 1000)),
        result=result,
    )
