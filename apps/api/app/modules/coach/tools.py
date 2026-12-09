"""Closed, read-only tool registry. Profile/filter scope is server-owned."""

import asyncio
import json
from time import perf_counter
from typing import TYPE_CHECKING, Any, Literal

from pydantic import Field, ValidationError, model_validator
from starlette.concurrency import run_in_threadpool

from app.core.provenance import content_hash
from app.core.schemas import StrictModel
from app.modules.analytics.patterns import PatternService, PatternView, Population
from app.modules.analytics.recent import RECENT_MATCH_LIMIT, recent_matches
from app.modules.analytics.schemas import Dashboard
from app.modules.analytics.study import StudyExercise
from app.modules.coach.facts import annotate_meta_groups
from app.modules.coach.schemas import CoachAnswerDraft, ToolExecution
from app.modules.coach.window import MatchObservation
from app.modules.knowledge.schemas import KnowledgeSearch
from app.modules.meta.schemas import MetaQuery

if TYPE_CHECKING:
    from app.modules.knowledge.service import KnowledgeService
    from app.modules.meta.service import MetaService


class EmptyArguments(StrictModel):
    pass


class GroupArguments(StrictModel):
    max_groups: int = Field(default=6, ge=1, le=6, strict=True)


class MatchArguments(StrictModel):
    recent_index: int = Field(ge=1, le=50, strict=True)


class RecentArguments(StrictModel):
    count: int = Field(ge=1, le=RECENT_MATCH_LIMIT, strict=True)


class SearchArguments(StrictModel):
    query: str = Field(min_length=3, max_length=500)
    category: Literal["methodology", "fundamentals", "strategy", "patch"] | None = None


class PatternArguments(StrictModel):
    population: Population = "profile"
    view: PatternView = "unit_builds"
    character_id: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode="after")
    def character_scope(self) -> "PatternArguments":
        if self.character_id is not None and self.view != "unit_builds":
            raise ValueError("A champion filter requires the unit_builds view")
        return self


TOOLS: dict[str, tuple[type[StrictModel], str]] = {
    "get_meta_reference": (
        MetaQuery,
        "Resumos SALVOS do alto elo BR; nunca coleta. compositions/champions/builds/items; "
        "composition_items/composition_builds: itens/builds no núcleo; composition_units: com/sem; "
        "champion_roles/composition_roles: candidatos por equipamento (role, cost opcional); "
        "strategy=reroll em builds/composition_builds filtra custo 1–3, três estrelas e itens. "
        "composition_balance: distribuição dano/defesa; traits: patamares; "
        "contestation: lobby final. "
        "composition_key delimita núcleo exato; trait_name reúne núcleos da sinergia. "
        "trait_name e character_id aceitam nomes únicos. "
        "Leia resoluções: nome desconhecido/ambíguo não é pouca amostra. "
        "sort distingue frequência, desempenho, improvement e deterioration. "
        "Menor colocação é melhor. "
        "Comps pessoais: view=compositions, compare_recent_count=1..10 cruza todos os grupos. "
        "Servidor fixa set/patch. cost_scope distingue patch exato de catálogo estático do set.",
    ),
    "get_observed_patterns": (
        PatternArguments,
        "Estatísticas calculadas de campeão+estrelas+itens, formação exata ou nível FINAL. "
        "population=profile usa o recorte pessoal; collected_lobbies usa até 500 lobbies "
        "locais da mesma origem, set e fila (e patch quando filtrado). Não representa o meta. "
        "character_id aceita nome único ou ID do recorte; confira character_resolution. "
        "Nomes desconhecidos/ambíguos não são pouca amostra. "
        "Grupos ordenados por tamanho de amostra, com omissões e dados ausentes explícitos.",
    ),
    "get_recent_matches": (
        RecentArguments,
        "Analisa de 1 a 10 partidas recentes do recorte autorizado em UMA consulta. "
        "Retorna métricas calculadas, colocações e observações finais por partida, "
        "com omissões explícitas e nomes formatados. Não descreve decisões por rodada.",
    ),
    "search_knowledge": (
        SearchArguments,
        "Busca na pequena base curada, com vetores ou correspondência local de palavras. "
        "Use para fundamentos, economia, itens, slow roll, Fast 8, composições e estudo. "
        "Categoria opcional; omitir busca em todas. O backend fixa set/patch. "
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


def declarations(
    exercises: list[StudyExercise] | None = None,
    *,
    evidence_ids: list[str] | None = None,
    source_ids: list[str] | None = None,
    review_indices: list[int] | None = None,
    meta_claims: bool = True,
) -> list[dict[str, Any]]:
    final_schema = CoachAnswerDraft.model_json_schema()
    final_schema["properties"].pop("numeric_claims")
    if meta_claims:
        final_schema["properties"]["answer"]["description"] = (
            "Escreva números de meta como {{fact_prefix.metric}}, por exemplo "
            "{{m1g1.average_placement}}, {{m1g1.board_count}} ou {{m1g1.cost}}. "
            "O servidor insere o valor e o símbolo % das taxas. Não copie hashes."
        )
    reviews = final_schema["properties"]["match_observations"]
    reviews["items"] = MatchObservation.model_json_schema()
    final_schema.pop("$defs", None)
    if review_indices is not None:
        reviews["minItems"] = reviews["maxItems"] = len(review_indices)
        if review_indices:
            reviews["items"]["properties"]["recent_index"]["enum"] = review_indices
        final_schema["required"].append("match_observations")
    if exercises is not None:
        if exercises:
            final_schema["properties"]["exercise_id"]["anyOf"][0]["enum"] = [
                exercise.exercise_id for exercise in exercises
            ]
        else:
            final_schema["properties"].pop("exercise_id")
    for name, choices in (("evidence_ids", evidence_ids), ("source_ids", source_ids)):
        if choices is not None:
            field = final_schema["properties"][name]
            if choices:
                field["items"]["enum"] = sorted(set(choices))
            else:
                field["maxItems"] = 0
    if evidence_ids is not None and not evidence_ids:
        final_schema["properties"]["evidence_status"]["enum"] = ["insufficient"]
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
            "parameters_json_schema": final_schema,
        }
    ]


def tool_data(name: str, arguments: dict[str, int], dashboard: Dashboard) -> dict[str, object]:
    if name == "get_recent_matches":
        return recent_matches(dashboard.matches, arguments["count"]).model_dump(mode="json")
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
            "units": [u.model_dump(mode="json", exclude={"rarity"}) for u in match.units[:12]],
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
    patterns: PatternService | None = None,
    meta: "MetaService | None" = None,
    meta_snapshot_id: str | None = None,
) -> ToolExecution:
    started = perf_counter()
    safe_args: dict[str, int | str] = {}
    error: str | None = None
    result: dict[str, object] = {}
    data: dict[str, object]
    source_snapshot_hash: str | None = None
    if name not in TOOLS:
        error = "tool_not_allowed"
    else:
        try:
            validated = TOOLS[name][0].model_validate(arguments)
            safe_args = validated.model_dump(exclude_none=True)
            async with asyncio.timeout(timeout_seconds):
                if name == "get_meta_reference":
                    if meta is None or not isinstance(validated, MetaQuery):
                        raise RuntimeError("Meta reference not configured")
                    if dashboard.player.source != "riot":
                        data = {
                            "status": "unavailable",
                            "groups": [],
                            "sample": None,
                            "limitations": ["O perfil demo não usa referência real de alto elo."],
                        }
                    else:
                        data = await run_in_threadpool(
                            meta.tool_report,
                            set_number,
                            patch,
                            validated,
                            dashboard.matches,
                            meta_snapshot_id,
                        )
                        data = annotate_meta_groups(data, evidence_id)
                        sample = data.get("sample")
                        if isinstance(sample, dict):
                            source_snapshot_hash = str(sample["source_hash"])
                            if validated.compare_recent_count is not None:
                                source_snapshot_hash = content_hash(
                                    {
                                        "reference": source_snapshot_hash,
                                        "personal": [
                                            match.model_dump(mode="json")
                                            for match in dashboard.matches[
                                                : validated.compare_recent_count
                                            ]
                                        ],
                                    }
                                )
                elif name == "get_observed_patterns":
                    if patterns is None or not isinstance(validated, PatternArguments):
                        raise RuntimeError("Pattern service not configured")
                    data = await run_in_threadpool(
                        patterns.tool_report,
                        dashboard,
                        validated.population,
                        validated.view,
                        patch,
                        validated.character_id,
                    )
                    source_snapshot_hash = str(data.pop("reference_hash"))
                elif name == "search_knowledge":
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
                    "match_count": data["analyzed_count"]
                    if name == "get_recent_matches"
                    else data["board_count"]
                    if name == "get_observed_patterns"
                    else dashboard.metrics.match_count,
                },
                "data": data,
                "limitations": dashboard.limitations,
            }
            if name == "get_meta_reference":
                sample = data.get("sample")
                result["scope"] = {
                    "source": "riot",
                    "set": set_number,
                    "queue_id": 1100,
                    "match_count": sample.get("game_count", 0) if isinstance(sample, dict) else 0,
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
        source_snapshot_hash=source_snapshot_hash,
        id=evidence_id,
        name=name if name in TOOLS else "unrecognized_tool",
        arguments=safe_args,
        status="error" if error else "success",
        error_code=error,
        latency_ms=max(0, round((perf_counter() - started) * 1000)),
        result=result,
    )
