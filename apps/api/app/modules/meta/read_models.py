"""Map persisted groups into typed results; no acquisition or generation."""

from sqlalchemy.orm import Session

from app.core.provenance import content_hash
from app.modules.meta.models import MetaGroupRow
from app.modules.meta.schemas import GroupStatistics, MetaGroup, MetaQuery, Outcome, ReferenceSample
from app.modules.players.catalog import display_name
from app.modules.players.item_roles import item_category


def outcome(row: MetaGroupRow, boards: int) -> Outcome:
    return Outcome(
        board_count=row.count,
        average_placement=round(row.placement_sum / row.count, 3),
        top_four_rate=round(row.top_four / row.count * 100, 2),
        win_rate=round(row.wins / row.count * 100, 2),
        presence_rate=round(row.count / boards * 100, 2),
    )


def map_group(
    session: Session, value: MetaGroupRow, sample: ReferenceSample, window: str, query: MetaQuery
) -> MetaGroup:
    row = MetaGroupRow
    boards = sample.recent_boards if window == "recent" else sample.board_count
    details = value.details
    group = MetaGroup.model_validate(
        {
            **details,
            "key": value.key,
            "character_id": value.character_id,
            "stars": value.stars or None,
            "cost": value.cost,
            "outcome": outcome(value, boards),
            "small_sample": value.count < 20,
        }
    )
    if query.view in {"builds", "composition_builds"}:
        group.item_record_count = max(len(group.item_names), len(group.item_ids))
    if window == "recent":
        old = session.get(MetaGroupRow, (sample.snapshot_id, value.view, "previous", value.key))
        if old is not None and sample.previous_boards:
            group.previous = outcome(old, sample.previous_boards)
            group.placement_improvement = round(
                old.placement_sum / old.count - value.placement_sum / value.count, 3
            )
    if query.view == "composition_units":
        group.comparison_status = "no_counterpart"
        counterpart_definition = {
            key: value for key, value in details.items() if key != "statistics"
        }
        counterpart_definition["unit_present"] = False
        other_key = content_hash(
            {"view": "composition_units", "definition": counterpart_definition}
        )
        other = session.get(row, (sample.snapshot_id, "composition_units", window, other_key))
        if other is not None:
            group.counterpart = outcome(other, boards)
            group.counterpart_statistics = GroupStatistics.model_validate(
                other.details["statistics"]
            )
            group.counterpart_small_sample = other.count < max(20, query.min_samples)
            with_small = value.count < max(20, query.min_samples)
            group.comparison_status = (
                "insufficient_both"
                if with_small and group.counterpart_small_sample
                else "insufficient_with"
                if with_small
                else "insufficient_without"
                if group.counterpart_small_sample
                else "sufficient"
            )
            if group.comparison_status == "sufficient":
                group.counterpart_placement_delta = round(
                    value.placement_sum / value.count - other.placement_sum / other.count,
                    3,
                )
                group.counterpart_top_four_delta = round(
                    100 * (value.top_four / value.count - other.top_four / other.count),
                    2,
                )
    if group.composition_key is not None:
        core_row = session.get(
            row, (sample.snapshot_id, "compositions", window, group.composition_key)
        )
        if core_row is not None:
            group.context_board_count = core_row.count
            group.context_presence_rate = round(value.count / core_row.count * 100, 2)
        if core_row is not None and query.view == "contestation" and group.statistics is not None:
            core_stats = GroupStatistics.model_validate(core_row.details["statistics"])
            group.context_game_rate = round(
                group.statistics.contributing_games / core_stats.contributing_games * 100,
                2,
            )
    # Presentation only: raw identifiers, group keys and historical rows stay intact.
    if group.character_id:
        group.label = display_name("champion", group.character_id, sample.set_number, sample.patch)
        if value.view == "compositions" and group.trait:
            group.label += " · " + display_name(
                "trait", group.trait, sample.set_number, sample.patch
            )
    elif value.view == "traits" and group.trait:
        group.label = display_name("trait", group.trait, sample.set_number, sample.patch)
    elif group.equipment_balance:
        group.label = {
            "damage_heavy": "Mais itens de dano",
            "defense_heavy": "Mais itens de defesa",
            "balanced": "Dano e defesa equilibrados",
            "unclassified": "Classificação insuficiente",
        }[group.equipment_balance]
    group.item_labels = [
        display_name("item", identifier, sample.set_number, sample.patch)
        for identifier in group.item_names
    ]
    group.item_categories = [
        item_category(identifier, sample.set_number) for identifier in group.item_names
    ]
    return group
