"""A bounded, de-identified evidence catalog. No player identity reaches the model."""

import hashlib
import json
from dataclasses import dataclass, field, replace
from typing import Any

from app.core.config import Settings
from app.core.errors import AppError
from app.core.provenance import content_hash
from app.modules.analytics.lineage import input_manifest
from app.modules.analytics.observations import board_statistics, final_units, select_query_units
from app.modules.analytics.patterns import patterns
from app.modules.analytics.schemas import Dashboard
from app.modules.analytics.study import STUDY_VERSION, StudyExercise, study_catalog
from app.modules.diagnostics.prompt import PROMPT_ID, PROMPT_VERSION, SYSTEM_INSTRUCTION
from app.modules.diagnostics.schemas import (
    DiagnosisDraft,
    DiagnosisQuery,
    DiagnosisRetrieval,
    Evidence,
)
from app.modules.meta.schemas import MetaReferenceNotice, ReferenceSample
from app.modules.players.schemas import Match, Source


@dataclass(frozen=True)
class DiagnosisContext:
    fingerprint: str
    payload: str
    evidence: list[Evidence]
    sample_size: int
    limitations: list[str]
    source: Source
    manifest: dict[str, object]
    exercises: list[StudyExercise] = field(default_factory=list)
    knowledge_signature: str = ""
    retrieval: DiagnosisRetrieval | None = None
    query_units: list[str] = field(default_factory=list)
    meta_reference: MetaReferenceNotice | None = None


def build_context(
    dashboard: Dashboard,
    query: DiagnosisQuery,
    settings: Settings,
    scope: list[Match] | None = None,
    knowledge_signature: str = "",
    meta_reference: dict[str, object] | None = None,
) -> DiagnosisContext:
    evidence = [
        Evidence(
            id="sample",
            label="Escopo da amostra",
            match_count=dashboard.metrics.match_count,
            data={
                "source": dashboard.player.source,
                "set": dashboard.matches[0].set_number if dashboard.matches else None,
                "queue_id": query.queue_id,
                "patches": list(dict.fromkeys(m.patch for m in dashboard.matches)),
                "match_count": dashboard.metrics.match_count,
            },
        )
    ]
    for key, label in [
        ("average_placement", "Colocação média"),
        ("top_four_rate", "Taxa de Top 4 (%)"),
        ("win_rate", "Taxa de vitórias (%)"),
    ]:
        evidence.append(
            Evidence(
                id=f"metric.{key}",
                label=label,
                match_count=dashboard.metrics.match_count,
                data={"value": getattr(dashboard.metrics, key)},
            )
        )
    evidence.append(
        Evidence(
            id="comparison",
            label="Janelas consecutivas após os filtros",
            match_count=min(
                dashboard.comparison.recent.match_count, dashboard.comparison.previous.match_count
            ),
            data=dashboard.comparison.model_dump(mode="json"),
        )
    )
    evidence.append(
        Evidence(
            id="board.summary",
            label="Registros dos quadros finais, calculados no backend",
            match_count=len(dashboard.matches),
            data=board_statistics(dashboard.matches),
        )
    )
    for index, group in enumerate(dashboard.compositions[:6]):
        evidence.append(
            Evidence(
                id=f"group.{index}",
                label="Trait dominante por set, patch e fila",
                match_count=group.match_count,
                data=group.model_dump(mode="json"),
            )
        )
    observed = patterns(dashboard.matches, "profile", dashboard.player.source, "unit_builds", 2)
    if observed.groups:
        evidence.append(
            Evidence(
                id="patterns.unit_builds",
                label="Campeão, estrelas e itens: associações na amostra pessoal",
                match_count=min(g.metrics.match_count for g in observed.groups),
                data={
                    "groups": [
                        g.model_dump(mode="json", exclude={"reference"}) for g in observed.groups
                    ],
                    "omitted_groups": observed.omitted_groups,
                    "limitations": [
                        "Ordenados por frequência; amostra local, "
                        "sem efeito causal ou melhor build."
                    ],
                },
            )
        )
    if any(field.observed_count for field in observed.final_fields):
        evidence.append(
            Evidence(
                id="patterns.final_fields",
                label="Campos finais disponíveis",
                match_count=min(
                    f.observed_count for f in observed.final_fields if f.observed_count
                ),
                data={"fields": [f.model_dump(mode="json") for f in observed.final_fields]},
            )
        )
    for index, group in enumerate(dashboard.patches[:4]):
        evidence.append(
            Evidence(
                id=f"patch.{index}",
                label="Desempenho no patch",
                match_count=group.match_count,
                data=group.model_dump(mode="json"),
            )
        )
    # Omit match IDs, timestamps, profile IDs, rank, Riot ID and PUUID.
    for index, match in enumerate(dashboard.matches[:3]):
        evidence.append(
            Evidence(
                id=f"recent.{index}",
                label=f"Observação final recente {index + 1}",
                match_count=1,
                data={
                    "placement": match.placement,
                    "level": match.level,
                    "patch": match.patch,
                    "set": match.set_number,
                    **final_units(match),
                    "dominant_traits": [
                        t.name[:100]
                        for t in sorted(match.traits, key=lambda t: -t.num_units)
                        if t.tier_current > 0
                    ][:3],
                },
            )
        )
    if meta_reference is not None and meta_reference.get("status") == "ok":
        meta_sample = meta_reference.get("sample")
        if isinstance(meta_sample, dict):
            evidence.append(
                Evidence(
                    id="patterns.meta_reference",
                    label="Referência observada de alto elo BR",
                    match_count=int(meta_sample["game_count"]),
                    data=meta_reference,
                )
            )
    exercises = study_catalog(dashboard.matches)
    payload_data: dict[str, Any] = {
        "evidence": [e.model_dump(mode="json") for e in evidence],
        "limitations": dashboard.limitations,
        "exercise_catalog": [exercise.model_dump(mode="json") for exercise in exercises],
    }
    payload = bounded_payload(payload_data, settings)
    retained = {item["id"] for item in payload_data["evidence"]}
    evidence = [item for item in evidence if item.id in retained]
    schema = DiagnosisDraft.model_json_schema()
    if (
        len(payload) + len(SYSTEM_INSTRUCTION) + len(json.dumps(schema))
        > settings.ai_max_context_chars
    ):
        raise AppError(
            422,
            "ai_context_too_large",
            "O contexto ultrapassa o limite configurado. Reduza a amostra ou os patches.",
        )
    manifest = input_manifest(
        dashboard.matches if scope is None else scope,
        query.limit,
        context=payload,
        instruction=SYSTEM_INSTRUCTION,
        schema=schema,
    )
    cache_input = {
        "payload": payload,
        "matches": [m.id for m in dashboard.matches],
        "prompt": SYSTEM_INSTRUCTION,
        "prompt_id": PROMPT_ID,
        "version": PROMPT_VERSION,
        "model": settings.gemini_chat_model,
        "max_output_tokens": settings.ai_max_output_tokens,
        "schema": schema,
        "input_manifest": manifest,
        "knowledge_signature": knowledge_signature,
        "study_version": STUDY_VERSION,
    }
    fingerprint = hashlib.sha256(
        json.dumps(cache_input, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
    return DiagnosisContext(
        fingerprint,
        payload,
        evidence,
        dashboard.metrics.match_count,
        dashboard.limitations,
        dashboard.player.source,
        manifest,
        exercises,
        knowledge_signature,
        query_units=select_query_units(dashboard.matches[:3]),
        meta_reference=MetaReferenceNotice.from_sample(
            ReferenceSample.model_validate(meta_reference["sample"])
        )
        if meta_reference is not None and any(e.id == "patterns.meta_reference" for e in evidence)
        else None,
    )


def bounded_payload(payload: dict[str, object], settings: Settings) -> str:
    """Keep complete records/passages, disclose omissions, and preserve core metrics."""
    from typing import Any, cast

    data = cast(dict[str, Any], payload)
    overhead = len(SYSTEM_INSTRUCTION) + len(json.dumps(DiagnosisDraft.model_json_schema()))
    while True:
        rendered = json.dumps(data, ensure_ascii=False, sort_keys=True)
        if len(rendered) + overhead <= settings.ai_max_context_chars:
            return rendered
        recent = [item for item in data["evidence"] if item["id"].startswith("recent.")]
        hits = data.get("knowledge", {}).get("hits", [])
        optional = [
            e
            for e in data["evidence"]
            if e["id"].startswith("patterns.") and e["id"] != "patterns.meta_reference"
        ]
        if optional:
            data["evidence"].remove(optional[-1])
            data["omitted_pattern_sections"] = data.get("omitted_pattern_sections", 0) + 1
        elif len(recent) > 1 or (recent and not hits):
            data["evidence"].remove(recent[-1])
            data["omitted_recent_boards"] = data.get("omitted_recent_boards", 0) + 1
        elif hits:
            hits.pop()
            data["omitted_knowledge_hits"] = data.get("omitted_knowledge_hits", 0) + 1
        elif any(e["id"] == "patterns.meta_reference" for e in data["evidence"]):
            data["evidence"] = [e for e in data["evidence"] if e["id"] != "patterns.meta_reference"]
            data["omitted_pattern_sections"] = data.get("omitted_pattern_sections", 0) + 1
        else:
            raise AppError(
                422, "ai_context_too_large", "O contexto ultrapassa o limite configurado."
            )


def with_retrieval(
    context: DiagnosisContext, retrieval: DiagnosisRetrieval, settings: Settings
) -> DiagnosisContext:
    payload = json.loads(context.payload)
    payload["knowledge"] = {
        "status": retrieval.result.status,
        "limitation": retrieval.result.limitation,
        "hits": [
            hit.model_dump(mode="json", exclude={"source_url"}) for hit in retrieval.result.hits
        ],
    }
    rendered = bounded_payload(payload, settings)
    retrieval.included_source_ids = [hit["id"] for hit in payload["knowledge"]["hits"]]
    retained = {item["id"] for item in payload["evidence"]}
    manifest = {**context.manifest, "version": 2, "context_hash": content_hash(rendered)}
    manifest["retrieval"] = retrieval.model_dump(mode="json")
    limitations = list(context.limitations)
    if retrieval.result.status != "ok":
        limitations.append(
            "A base de estudo não estava disponível para esta análise; "
            "as observações usam apenas os dados finais salvos."
        )
    elif payload.get("omitted_knowledge_hits"):
        limitations.append("Nem todos os textos de apoio puderam ser usados nesta análise.")
    return replace(
        context,
        payload=rendered,
        evidence=[e for e in context.evidence if e.id in retained],
        manifest=manifest,
        retrieval=retrieval,
        limitations=limitations,
    )
