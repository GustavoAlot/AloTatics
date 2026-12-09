"""Verify declared numeric meta claims against this turn's actual bounded tool results.

This does not parse prose or prove that a narrative/recommendation is semantically correct.
"""

import math
from typing import Literal

from pydantic import Field

from app.core.errors import AppError
from app.core.observability import emit_event
from app.core.schemas import StrictModel

MetaMetric = Literal[
    "cost",
    "stars",
    "board_count",
    "average_placement",
    "top_four_rate",
    "win_rate",
    "presence_rate",
    "bottom_two_rate",
    "contributing_games",
    "placement_improvement",
    "counterpart_placement_delta",
    "counterpart_top_four_delta",
]
METRIC_PATHS: dict[MetaMetric, tuple[str, ...]] = {
    "cost": ("cost",),
    "stars": ("stars",),
    "board_count": ("outcome", "board_count"),
    "average_placement": ("outcome", "average_placement"),
    "top_four_rate": ("outcome", "top_four_rate"),
    "win_rate": ("outcome", "win_rate"),
    "presence_rate": ("outcome", "presence_rate"),
    "bottom_two_rate": ("statistics", "bottom_two_rate"),
    "contributing_games": ("statistics", "contributing_games"),
    "placement_improvement": ("placement_improvement",),
    "counterpart_placement_delta": ("counterpart_placement_delta",),
    "counterpart_top_four_delta": ("counterpart_top_four_delta",),
}


class MetaNumericClaim(StrictModel):
    evidence_id: str = Field(pattern=r"^tool\.\d+$")
    snapshot_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    group_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    window: Literal["all", "recent"]
    metric: MetaMetric
    value: float = Field(allow_inf_nan=False, strict=True)


def metric_value(group: dict[str, object], metric: MetaMetric) -> int | float | None:
    value: object = group
    for part in METRIC_PATHS[metric]:
        value = value.get(part) if isinstance(value, dict) else None
    if metric == "cost" and (type(value) is not int or not 0 <= value <= 20):
        return None
    if metric == "stars" and (type(value) is not int or not 1 <= value <= 4):
        return None
    return (
        value
        if isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)
        else None
    )


def numeric_rejection(
    code: str, reason: str, index: int = 0, metric: str | None = None
) -> AppError:
    # Reasons and metric names are server-owned; never log the model's raw answer/IDs.
    emit_event(
        "coach_numeric_rejected", error_code=code, reason=reason, claim_index=index, metric=metric
    )
    return AppError(
        502, code, "O Coach retornou uma estatística incompatível com os dados consultados."
    )


def validate_meta_claims(
    claims: list[MetaNumericClaim], evidence_ids: list[str], tools: list[dict[str, object]]
) -> None:
    for index, claim in enumerate(claims):
        tool = next((tool for tool in tools if tool.get("id") == claim.evidence_id), None)
        valid = tool is not None and claim.evidence_id in evidence_ids
        data: object = None
        if tool and tool.get("name") == "get_meta_reference" and tool.get("status") == "success":
            result = tool.get("result")
            data = result.get("data") if isinstance(result, dict) else None
        if not isinstance(data, dict) or data.get("status") != "ok":
            valid = False
            data = {}
        sample, query = data.get("sample"), data.get("query")
        if not isinstance(sample, dict) or sample.get("snapshot_id") != claim.snapshot_id:
            valid = False
        expected_window = (
            "recent"
            if isinstance(query, dict) and query.get("sort") in {"improvement", "deterioration"}
            else "all"
        )
        valid = valid and claim.window == expected_window
        groups = data.get("groups")
        group = (
            next(
                (g for g in groups if isinstance(g, dict) and g.get("key") == claim.group_key), None
            )
            if isinstance(groups, list)
            else None
        )
        actual = metric_value(group, claim.metric) if isinstance(group, dict) else None
        if (
            not valid
            or isinstance(actual, bool)
            or not isinstance(actual, (float, int))
            or not math.isclose(actual, claim.value, rel_tol=0, abs_tol=0.000001)
        ):
            reason = (
                "unreferenced_evidence"
                if claim.evidence_id not in evidence_ids
                else "unavailable_tool_data"
                if not data
                else "snapshot_mismatch"
                if not isinstance(sample, dict) or sample.get("snapshot_id") != claim.snapshot_id
                else "window_mismatch"
                if claim.window != expected_window
                else "unknown_group"
                if group is None
                else "unavailable_metric"
                if actual is None
                else "value_mismatch"
            )
            raise numeric_rejection("coach_invalid_numeric_claim", reason, index, claim.metric)
