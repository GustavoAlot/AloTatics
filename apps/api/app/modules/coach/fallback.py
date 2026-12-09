"""Useful verified results after a numeric validation failure; never reuse rejected prose."""

import re

from pydantic import ValidationError

from app.modules.coach.facts import fact_prefix, format_fact, meta_facts
from app.modules.coach.schemas import CoachAnswer, CoachTurn
from app.modules.meta.schemas import MetaReferenceNotice, ReferenceSample
from app.modules.players.identifiers import observation_name

SORT_LABELS = {
    "frequency": "frequência na amostra",
    "average_placement": "menor colocação média",
    "top_four_rate": "maior taxa de Top 4",
    "win_rate": "maior taxa de primeiro lugar",
    "bottom_two_rate": "menor taxa de 7º/8º lugar",
    "improvement": "melhora entre as duas metades da amostra",
    "deterioration": "piora entre as duas metades da amostra",
}


def reroll_requested(message: str) -> bool:
    """Explicit wording only; not a general strategy or conversation classifier."""
    return bool(re.search(r"\b(?:slow[\s-]*(?:roll|row)|re[\s-]?roll)\b", message, re.I))


def reroll_candidate(group: dict[str, object]) -> bool:
    cost, stars = group.get("cost"), group.get("stars")
    names, ids = group.get("item_names"), group.get("item_ids")
    records = max(
        len(names) if isinstance(names, list) else 0, len(ids) if isinstance(ids, list) else 0
    )
    return (
        type(cost) is int
        and cost in {1, 2, 3}
        and type(stars) is int
        and stars == 3
        and records >= 3
    )


def reference_fallback(turn: CoachTurn) -> CoachAnswer | None:
    # This result cannot substitute for an explicitly requested personal match review.
    if turn.match_request is not None:
        return None
    tools = [tool.model_dump() for tool in turn.tool_executions]
    facts = meta_facts(tools)
    tool = next(
        (tool for tool in reversed(turn.tool_executions) if tool.name == "get_meta_reference"), None
    )
    if tool is None or tool.status != "success":
        return None
    data = tool.result.get("data")
    if not isinstance(data, dict) or data.get("status") != "ok":
        return None
    groups, query = data.get("groups"), data.get("query")
    if not isinstance(groups, list) or not groups or not isinstance(query, dict):
        return None
    try:
        sample = ReferenceSample.model_validate(data.get("sample"))
    except ValidationError:
        return None
    candidates = list(enumerate(groups, 1))
    if reroll_requested(turn.message):
        candidates = [
            (index, group)
            for index, group in candidates
            if isinstance(group, dict)
            and query.get("view") in {"builds", "composition_builds"}
            and reroll_candidate(group)
        ]
        if not candidates:
            return CoachAnswer(
                answer_origin="verified_reference",
                answer="Não consegui concluir a seleção de slow roll: a consulta trouxe "
                "resultados gerais, sem identificar peças de custo 1 a 3 em três estrelas "
                "e com itens. Esses resultados não sustentam uma recomendação desse estilo.",
                evidence_status="insufficient",
                evidence_ids=[tool.id],
                suggested_exercise="",
                limitations=["A consulta disponível não atende ao recorte de reroll solicitado."],
                meta_reference=MetaReferenceNotice.from_sample(sample),
            )
    rows = []
    claims = []
    for index, group in candidates[:3]:
        if not isinstance(group, dict):
            continue
        prefix = fact_prefix(tool.id, index)
        selected = [
            facts.get(f"{prefix}.{metric}")
            for metric in ("average_placement", "top_four_rate", "board_count")
        ]
        if any(claim is None for claim in selected):
            continue
        verified = [claim for claim in selected if claim is not None]
        label = observation_name(str(group.get("label", "Grupo observado")), sample.set_number)
        cost = facts.get(f"{prefix}.cost")
        if cost is not None:
            label += f" (custo {format_fact(cost)} de ouro)"
            claims.append(cost)
        if query.get("view") in {"builds", "composition_builds"}:
            names, ids = group.get("item_names"), group.get("item_ids")
            labels = group.get("item_labels")
            items = (
                [str(label) for label in labels]
                if isinstance(labels, list)
                and labels
                and isinstance(names, list)
                and len(labels) == len(names)
                else [observation_name(str(item), sample.set_number) for item in names]
                if isinstance(names, list) and names
                else [f"item {value}" for value in ids]
                if isinstance(ids, list)
                else []
            )
            if items:
                label += ": " + " + ".join(items[:10])
        stars = facts.get(f"{prefix}.stars")
        if stars is not None:
            label += f" ({format_fact(stars)} estrelas)"
            claims.append(stars)
        mean, top_four, count = map(format_fact, verified)
        rows.append(f"- {label}: média {mean}; Top 4 {top_four}; {count} observações.")
        if group.get("comparison_status") not in {None, "sufficient"}:
            rows[-1] += " Sem suporte suficiente para comparar com/sem a unidade."
        claims.extend(verified)
    if not rows:
        return None
    sorting = SORT_LABELS.get(str(query.get("sort")), "ordem da consulta")
    return CoachAnswer(
        answer_origin="verified_reference",
        answer="Não consegui confirmar a interpretação gerada. "
        f"Estes são os resultados consultados, ordenados por {sorting}:\n\n"
        + "\n".join(rows)
        + "\n\nSão resultados observados na amostra, não uma garantia de desempenho.",
        numeric_claims=claims,
        evidence_status="grounded",
        evidence_ids=[tool.id],
        suggested_exercise="",
        limitations=[
            "Interpretação não confirmada; apresentados somente os resultados "
            "verificados da consulta.",
            "Nomes de itens sem rótulo revisado são formatados a partir do identificador; "
            "não são traduções confirmadas.",
        ],
        meta_reference=MetaReferenceNotice.from_sample(sample),
    )
