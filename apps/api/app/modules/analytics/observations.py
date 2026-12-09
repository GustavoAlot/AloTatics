"""Deterministic descriptions of recorded final boards, without causal inference."""

from collections import Counter

from pydantic import JsonValue

from app.modules.players.schemas import Match, Unit


def item_record_count(unit: Unit) -> int:
    # The API's identifiers/names describe the same slots, never add both lists.
    return max(len(unit.item_ids), len(unit.item_names))


def select_query_units(matches: list[Match], limit: int = 3) -> list[str]:
    """Prioritize recorded equipment/stars/presence, without inferring champion roles."""
    quality: dict[str, tuple[int, int, int]] = {}
    for match in matches:
        seen: set[str] = set()
        for unit in match.units:
            previous = quality.get(unit.character_id, (0, 0, 0))
            quality[unit.character_id] = (
                max(previous[0], item_record_count(unit)),
                max(previous[1], unit.tier),
                previous[2] + (unit.character_id not in seen),
            )
            seen.add(unit.character_id)
    return sorted(quality, key=lambda name: (*(-v for v in quality[name]), name))[:limit]


def board_statistics(matches: list[Match]) -> dict[str, JsonValue]:
    units = [unit for match in matches for unit in match.units]
    return {
        "match_count": len(matches),
        "average_final_level": round(sum(m.level for m in matches) / len(matches), 2)
        if matches
        else None,
        "final_levels": dict(sorted(Counter(str(m.level) for m in matches).items())),
        "recorded_units": len(units),
        "units_with_item_records": sum(item_record_count(u) > 0 for u in units),
        "equipped_item_records": sum(item_record_count(u) for u in units),
        "boards_with_units_at_least_three_stars": sum(
            any(u.tier >= 3 for u in m.units) for m in matches
        ),
        "limitation": (
            "Contagens descrevem registros finais; não identificam carry, custo, "
            "inventário no banco, itens completos, compras ou momento dos upgrades."
        ),
    }


def final_units(match: Match, limit: int = 8) -> dict[str, JsonValue]:
    return {
        "observed_unit_count": len(match.units),
        "omitted_units": max(0, len(match.units) - limit),
        "units": [
            {
                "character_id": unit.character_id[:100],
                "stars": unit.tier,
                "item_names": [name[:80] for name in unit.item_names[:3]],
                "item_ids": [item for item in unit.item_ids[:3]],
                "item_record_count": item_record_count(unit),
                "omitted_item_names": max(0, len(unit.item_names) - 3),
                "omitted_item_ids": max(0, len(unit.item_ids) - 3),
            }
            for unit in sorted(
                match.units,
                key=lambda unit: (-item_record_count(unit), -unit.tier, unit.character_id),
            )[:limit]
        ],
    }
