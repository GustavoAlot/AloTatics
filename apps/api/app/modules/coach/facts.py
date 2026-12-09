"""Current-turn short references; the server renders numbers and persists canonical claims."""

import re
from typing import Any

from pydantic import ValidationError

from app.modules.coach.claims import (
    METRIC_PATHS,
    MetaNumericClaim,
    metric_value,
    numeric_rejection,
)

SLOT = re.compile(r"\{\{([^{}]{1,100})\}\}")
PREFIX = re.compile(r"^tool\.([1-9]\d*)$")
MAX_CLAIMS = 24


def fact_prefix(evidence_id: str, index: int) -> str:
    match = PREFIX.fullmatch(evidence_id)
    return f"m{match[1]}g{index}" if match else ""


def annotate_meta_groups(data: dict[str, object], evidence_id: str) -> dict[str, object]:
    groups = data.get("groups")
    if data.get("status") != "ok" or not isinstance(groups, list):
        return data
    return {
        **data,
        "groups": [
            {**group, "fact_prefix": fact_prefix(evidence_id, index)}
            if isinstance(group, dict)
            else group
            for index, group in enumerate(groups, 1)
        ],
    }


def meta_facts(tools: list[dict[str, object]]) -> dict[str, MetaNumericClaim]:
    facts: dict[str, MetaNumericClaim] = {}
    for tool in tools:
        if tool.get("name") != "get_meta_reference" or tool.get("status") != "success":
            continue
        result = tool.get("result")
        data = result.get("data") if isinstance(result, dict) else None
        if not isinstance(data, dict) or data.get("status") != "ok":
            continue
        sample, groups, query = data.get("sample"), data.get("groups"), data.get("query")
        if not isinstance(sample, dict) or not isinstance(groups, list):
            continue
        window = (
            "recent"
            if isinstance(query, dict) and query.get("sort") in {"improvement", "deterioration"}
            else "all"
        )
        evidence_id = str(tool.get("id", ""))
        for index, group in enumerate(groups[:8], 1):
            if not isinstance(group, dict):
                continue
            prefix = fact_prefix(evidence_id, index)
            for metric in METRIC_PATHS:
                value = metric_value(group, metric)
                if value is None or not prefix:
                    continue
                try:
                    claim = MetaNumericClaim(
                        evidence_id=evidence_id,
                        snapshot_id=sample.get("snapshot_id"),
                        group_key=group.get("key"),
                        window=window,
                        metric=metric,
                        value=value,
                    )
                except ValidationError:
                    continue
                facts[f"{prefix}.{metric}"] = claim
    return facts


def format_fact(claim: MetaNumericClaim) -> str:
    if claim.metric in {"cost", "stars", "board_count", "contributing_games"}:
        return str(int(claim.value))
    value = f"{claim.value:.2f}".replace(".", ",")
    if claim.metric == "counterpart_top_four_delta":
        return value + " p.p."
    return value + "%" if claim.metric.endswith("_rate") else value


def render_meta_facts(payload: dict[str, Any], tools: list[dict[str, object]]) -> dict[str, Any]:
    """Only replace explicit known slots, never arbitrary prose numbers or identifiers."""
    facts = meta_facts(tools)
    referenced = payload.get("evidence_ids", [])
    used: dict[str, MetaNumericClaim] = {}

    def replace(match: re.Match[str]) -> str:
        key = match[1].strip()
        claim = facts.get(key)
        if claim is None or claim.evidence_id not in referenced:
            raise numeric_rejection(
                "coach_invalid_numeric_reference", "unknown_or_unreferenced_fact"
            )
        used[key] = claim
        if len(used) > MAX_CLAIMS:
            raise numeric_rejection("coach_invalid_numeric_reference", "too_many_facts")
        return format_fact(claim)

    def render(value: Any) -> Any:
        if isinstance(value, str):
            rendered = SLOT.sub(replace, value)
            if "{{" in rendered or "}}" in rendered:
                raise numeric_rejection("coach_invalid_numeric_reference", "malformed_fact_slot")
            return rendered
        if isinstance(value, list):
            return [render(item) for item in value]
        if isinstance(value, dict):
            return {key: render(item) for key, item in value.items()}
        return value

    updated = {**payload}
    for field in ("answer", "limitations", "match_observations"):
        if field in updated:
            updated[field] = render(updated[field])
    claims = [*updated.get("numeric_claims", []), *(claim.model_dump() for claim in used.values())]
    if len(claims) > MAX_CLAIMS:
        raise numeric_rejection("coach_invalid_numeric_reference", "too_many_facts")
    updated["numeric_claims"] = claims
    return updated
