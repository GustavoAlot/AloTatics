"""Bounded SQL selection; only validated filters and fixed expressions are accepted."""

from typing import Any

from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement

from app.modules.meta.models import MetaGroupRow
from app.modules.meta.schemas import MetaQuery


def select_groups(
    snapshot_id: str, query: MetaQuery, character_id: str | None, trait: str | None
) -> tuple[Select[MetaGroupRow], str]:
    row = MetaGroupRow
    window = "recent" if query.sort in {"improvement", "deterioration"} else "all"
    selected = select(row).where(
        row.snapshot_id == snapshot_id,
        row.view == query.view,
        row.window == window,
        row.count >= query.min_samples,
    )
    if character_id is not None:
        selected = selected.where(row.character_id == character_id)
    if query.composition_key is not None:
        selected = selected.where(row.composition_key == query.composition_key)
    if trait is not None:
        selected = selected.where(row.trait_id == trait)
    if query.role is not None:
        selected = selected.where(row.details["role"].as_string() == query.role)
    if query.view == "composition_units":
        selected = selected.where(row.unit_present.is_(True))
    if query.stars is not None:
        selected = selected.where(row.stars == query.stars)
    elif query.view == "champions":
        selected = selected.where(row.stars == 0)
    if query.cost is not None:
        selected = selected.where(row.cost == query.cost)
    if query.strategy == "reroll":
        selected = selected.where(row.cost.in_([1, 2, 3]))
    if query.min_item_records is not None:
        names = func.coalesce(func.json_array_length(row.details["item_names"]), 0)
        ids = func.coalesce(func.json_array_length(row.details["item_ids"]), 0)
        selected = selected.where(case((names > ids, names), else_=ids) >= query.min_item_records)
    metric: ColumnElement[Any] = row.count * 1.0
    ascending = False
    if query.sort == "average_placement":
        metric, ascending = row.placement_sum * 1.0 / row.count, True
    elif query.sort == "top_four_rate":
        metric = row.top_four * 1.0 / row.count
    elif query.sort == "win_rate":
        metric = row.wins * 1.0 / row.count
    elif query.sort == "bottom_two_rate":
        metric, ascending = row.details["statistics"]["bottom_two_rate"].as_float(), True
    elif query.sort in {"improvement", "deterioration"}:
        ascending = query.sort == "deterioration"
        previous = aliased(row)
        selected = selected.join(
            previous,
            (previous.snapshot_id == row.snapshot_id)
            & (previous.view == row.view)
            & (previous.key == row.key)
            & (previous.window == "previous")
            & (previous.count >= query.min_samples),
        )
        metric = previous.placement_sum * 1.0 / previous.count - row.placement_sum * 1.0 / row.count
    return selected.order_by(
        metric.asc() if ascending else metric.desc(), row.count.desc(), row.key
    ).limit(query.top_k), window
