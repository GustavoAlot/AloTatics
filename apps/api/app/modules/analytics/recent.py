"""Bounded observations and deterministic metrics for an ordinal recent-match window."""

import json
import re

from pydantic import Field

from app.core.schemas import StrictModel
from app.modules.analytics.observations import item_record_count
from app.modules.analytics.schemas import Metrics
from app.modules.analytics.service import calculate_metrics
from app.modules.players.identifiers import observation_name
from app.modules.players.schemas import Match

RECENT_MATCH_LIMIT = 10
WINDOW_DATA_CHAR_LIMIT = 6500


class RecentUnit(StrictModel):
    name: str
    stars: int
    items: list[str]
    omitted_items: int


class RecentTrait(StrictModel):
    name: str
    units: int
    tier: int


class RecentBoard(StrictModel):
    recent_index: int
    placement: int
    level: int
    patch: str | None
    units: list[RecentUnit]
    omitted_units: int
    traits: list[RecentTrait]
    omitted_traits: int


class RecentMatchBatch(StrictModel):
    requested_count: int = Field(ge=1, le=RECENT_MATCH_LIMIT)
    analyzed_count: int = Field(ge=0, le=RECENT_MATCH_LIMIT)
    complete: bool
    metrics: Metrics
    placement_counts: dict[str, int] = Field(default_factory=dict)
    patch_count: int
    matches: list[RecentBoard] = Field(max_length=RECENT_MATCH_LIMIT)


def recent_matches(matches: list[Match], count: int) -> RecentMatchBatch:
    if not 1 <= count <= RECENT_MATCH_LIMIT:
        raise ValueError("Recent window outside the bounded contract")
    selected = matches[:count]
    boards = []
    for index, match in enumerate(selected, 1):
        units = []
        for unit in sorted(
            match.units, key=lambda u: (-item_record_count(u), -u.tier, u.character_id)
        )[:8]:
            items = (
                [observation_name(name, match.set_number) for name in unit.item_names[:3]]
                if unit.item_names
                else [f"Item ID {item}" for item in unit.item_ids[:3]]
            )
            units.append(
                RecentUnit(
                    name=observation_name(unit.character_id, match.set_number),
                    stars=unit.tier,
                    items=items,
                    omitted_items=max(0, item_record_count(unit) - len(items)),
                )
            )
        active = sorted(
            (trait for trait in match.traits if trait.tier_current > 0),
            key=lambda trait: (-trait.num_units, -trait.tier_current, trait.name),
        )
        known_patch = re.fullmatch(r"\d{1,3}\.\d{1,3}[a-z]?", match.patch)
        boards.append(
            RecentBoard(
                recent_index=index,
                placement=match.placement,
                level=match.level,
                patch=match.patch if known_patch else None,
                units=units,
                omitted_units=max(0, len(match.units) - len(units)),
                traits=[
                    RecentTrait(
                        name=observation_name(trait.name, match.set_number),
                        units=trait.num_units,
                        tier=trait.tier_current,
                    )
                    for trait in active[:3]
                ],
                omitted_traits=max(0, len(active) - 3),
            )
        )
    result = RecentMatchBatch(
        requested_count=count,
        analyzed_count=len(selected),
        complete=len(selected) == count,
        metrics=calculate_metrics(selected),
        placement_counts={
            str(place): sum(m.placement == place for m in selected) for place in range(1, 9)
        },
        patch_count=len({match.patch for match in selected}),
        matches=boards,
    )
    # Drop complete observations, never games or denominators, to fit existing tool/context limits.
    while len(json.dumps(result.model_dump(), ensure_ascii=False)) > WINDOW_DATA_CHAR_LIMIT:
        candidates = [board for board in boards if board.units]
        if candidates:
            board = max(candidates, key=lambda item: (len(item.units), item.recent_index))
            board.units.pop()
            board.omitted_units += 1
        else:
            candidates = [board for board in boards if board.traits]
            if not candidates:
                raise ValueError("Window metadata exceeds the bounded contract")
            board = max(candidates, key=lambda item: (len(item.traits), item.recent_index))
            board.traits.pop()
            board.omitted_traits += 1
    return result
