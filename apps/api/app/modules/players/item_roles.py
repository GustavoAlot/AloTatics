"""Authored equipment heuristics, not official roles or observed damage telemetry."""

import re
from typing import Literal

from app.modules.players.schemas import Unit

POLICY_VERSION = "equipment-v1"
ItemCategory = Literal["damage", "defense", "hybrid", "utility", "component", "unknown"]
# Explicit standard item families. Radiant suffixes share the family policy; artifacts,
# emblems, consumables and new items remain unknown rather than guessing their effects.
FAMILIES: dict[ItemCategory, frozenset[str]] = {
    "damage": frozenset(
        {
            "ArchangelsStaff",
            "BlueBuff",
            "Deathblade",
            "GiantSlayer",
            "GuinsoosRageblade",
            "HextechGunblade",
            "InfinityEdge",
            "JeweledGauntlet",
            "KrakensFury",
            "LastWhisper",
            "NashorsTooth",
            "RabadonsDeathcap",
            "RedBuff",
            "SpearOfShojin",
            "StrikersFlail",
            "VoidStaff",
        }
    ),
    "defense": frozenset(
        {
            "BrambleVest",
            "DragonsClaw",
            "Evenshroud",
            "GargoyleStoneplate",
            "ProtectorsVow",
            "SpiritVisage",
            "SteadfastHeart",
            "SunfireCape",
            "WarmogsArmor",
        }
    ),
    "hybrid": frozenset(
        {"Bloodthirster", "Crownguard", "HandOfJustice", "SteraksGage", "TitansResolve"}
    ),
    "utility": frozenset(
        {"AdaptiveHelm", "EdgeOfNight", "IonicSpark", "Morellonomicon", "Quicksilver"}
    ),
    "component": frozenset(),
    "unknown": frozenset(),
}


def item_category(identifier: str, set_number: int) -> ItemCategory:
    # This first policy was reviewed for Set 19. Identity coverage is independent.
    if set_number != 19 or not identifier.startswith("DA_"):
        return "unknown"
    family = identifier.removeprefix("DA_")
    if family.startswith("Component_"):
        return "component"
    family = re.sub(r"_?Radiant$", "", family)
    return next((category for category, names in FAMILIES.items() if family in names), "unknown")


def equipment_counts(unit: Unit, set_number: int) -> tuple[int, int, int]:
    categories = [item_category(identifier, set_number) for identifier in unit.item_names]
    damage = sum(category in {"damage", "hybrid"} for category in categories)
    defense = sum(category in {"defense", "hybrid"} for category in categories)
    unknown = max(len(unit.item_names), len(unit.item_ids)) - sum(
        category != "unknown" for category in categories
    )
    return damage, defense, unknown


def infer_roles(units: list[Unit], set_number: int) -> list[tuple[Unit, str, bool]]:
    """Keep all ties; a unique role is never selected by identifier or list order."""
    counts = [(unit, *equipment_counts(unit, set_number)[:2]) for unit in units]
    offensive = sorted({damage for _, damage, _ in counts if damage > 0}, reverse=True)
    result: list[tuple[Unit, str, bool]] = []
    for role, field, score in (
        ("primary_carry", 1, offensive[0] if offensive else 0),
        ("secondary_carry", 1, offensive[1] if len(offensive) > 1 else 0),
        ("tank", 2, max((defense for _, _, defense in counts), default=0)),
    ):
        candidates = [row[0] for row in counts if score > 0 and row[field] == score]
        tied = len({unit.character_id for unit in candidates}) > 1
        result.extend((unit, role, tied) for unit in candidates)
    return result
