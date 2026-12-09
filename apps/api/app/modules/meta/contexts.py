"""Additional final-board group definitions; never infer actions or an optimal roster."""

from typing import Any

from app.modules.players.identifiers import observation_name
from app.modules.players.item_roles import equipment_counts, infer_roles
from app.modules.players.schemas import AnonymousBoard


def contextual_definitions(
    board: AnonymousBoard,
    set_number: int,
    core: dict[str, Any] | None,
    core_key: str | None,
    unit_universe: set[str],
    legacy: list[tuple[str, dict[str, Any]]],
    contest_size: int,
) -> list[tuple[str, dict[str, Any]]]:
    result: list[tuple[str, dict[str, Any]]] = [
        (
            "traits",
            {
                "label": observation_name(trait.name, set_number),
                "character_id": None,
                "stars": 0,
                "cost": None,
                "trait": trait.name,
                "trait_tier": trait.tier_current,
                "trait_units": trait.num_units,
            },
        )
        for trait in board.traits
        if trait.tier_current > 0
    ]
    role_definitions = []
    costs = {
        details["character_id"]: details.get("cost")
        for view, details in legacy
        if view == "champions"
    }
    for unit, role, _ in infer_roles(board.units, set_number):
        role_definitions.append(
            {
                "label": observation_name(unit.character_id, set_number),
                "character_id": unit.character_id,
                "stars": 0,
                "cost": costs.get(unit.character_id),
                "role": role,
            }
        )
    result.extend(("champion_roles", details) for details in role_definitions)
    if core is None or core_key is None:
        return result
    context = {
        "composition_key": core_key,
        "composition_label": core["label"],
        "trait": core["trait"],
    }
    for details in role_definitions:
        result.append(
            (
                "composition_roles",
                {
                    **context,
                    **details,
                },
            )
        )
    equipment = [equipment_counts(unit, set_number) for unit in board.units]
    damage = sum(row[0] for row in equipment)
    defense = sum(row[1] for row in equipment)
    unknown = sum(row[2] for row in equipment)
    balance = (
        "unclassified"
        if damage + defense == 0 or unknown > damage + defense
        else "damage_heavy"
        if damage > defense + 1
        else "defense_heavy"
        if defense > damage + 1
        else "balanced"
    )
    result.append(
        (
            "composition_balance",
            {
                **context,
                "label": balance,
                "character_id": None,
                "stars": 0,
                "cost": None,
                "equipment_balance": balance,
            },
        )
    )
    for view, details in legacy:
        if view in {"items", "builds"}:
            result.append((f"composition_{view}", {**details, **context}))
    present = {unit.character_id for unit in board.units}
    for identifier in sorted(unit_universe):
        result.append(
            (
                "composition_units",
                {
                    **context,
                    "label": observation_name(identifier, set_number),
                    "character_id": identifier,
                    "stars": 0,
                    "cost": None,
                    "unit_present": identifier in present,
                },
            )
        )
    result.append(
        (
            "contestation",
            {**core, **context, "contest_size": contest_size},
        )
    )
    return result
