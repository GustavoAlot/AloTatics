"""A bounded, de-identified evidence catalog. No player identity reaches the model."""

import hashlib
import json
from dataclasses import dataclass

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.analytics.lineage import input_manifest
from app.modules.analytics.schemas import Dashboard
from app.modules.diagnostics.prompt import PROMPT_ID, PROMPT_VERSION, SYSTEM_INSTRUCTION
from app.modules.diagnostics.schemas import Diagnosis, DiagnosisQuery, Evidence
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


def build_context(
    dashboard: Dashboard,
    query: DiagnosisQuery,
    settings: Settings,
    scope: list[Match] | None = None,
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
    for index, group in enumerate(dashboard.compositions[:6]):
        evidence.append(
            Evidence(
                id=f"group.{index}",
                label="Trait dominante por set, patch e fila",
                match_count=group.match_count,
                data=group.model_dump(mode="json"),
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
                    "dominant_traits": [
                        t.name[:100]
                        for t in sorted(match.traits, key=lambda t: -t.num_units)
                        if t.tier_current > 0
                    ][:3],
                },
            )
        )
    payload = json.dumps(
        {
            "evidence": [e.model_dump(mode="json") for e in evidence],
            "limitations": dashboard.limitations,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    schema = Diagnosis.model_json_schema()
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
    )
