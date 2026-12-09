"""Reviewed official static metadata; no runtime network or rarity-to-cost inference."""

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import Field

from app.core.provenance import content_hash
from app.core.schemas import StrictModel
from app.modules.players.identifiers import observation_name
from app.modules.players.item_roles import FAMILIES, POLICY_VERSION

CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "game-reference.json"
IDENTITY_PATH = CATALOG_PATH.with_name("game-identity.json")


class UnitReference(StrictModel):
    name: str
    cost: int | None = Field(default=None, ge=0, le=20)
    required_player_level: int | None = Field(default=None, ge=0, le=20)
    requires_post_combat_unlock: bool | None = None
    field_in_combat: bool | None = None
    unlock_conditions: list[str] = Field(default_factory=list)
    source_urls: list[str]
    source_version: str


@lru_cache(maxsize=1)
def _catalog() -> dict[str, object]:
    return dict(json.loads(CATALOG_PATH.read_text(encoding="utf-8")))


def unit_reference(set_number: int, patch: str, character_id: str) -> UnitReference | None:
    # Only reviewed exact patch+set pairs. An unknown version never inherits current costs.
    scope = _catalog().get(f"{set_number}:{patch}")
    if not isinstance(scope, dict):
        return None
    value = scope.get(character_id)
    return UnitReference.model_validate(value) if value is not None else None


def reviewed_unit_reference(set_number: int, patch: str, character_id: str) -> UnitReference | None:
    """An unknown match patch may use explicitly labeled same-set static metadata.

    Never fall back from an explicit, incompatible patch. Costs still come only
    from the official cost field, never rarity or the model's memory.
    """
    exact = unit_reference(set_number, patch, character_id)
    if exact is not None or re.fullmatch(r"\d+\.\d+", patch):
        return exact
    scopes = sorted(
        (key for key in _catalog() if key.startswith(f"{set_number}:")),
        key=lambda key: tuple(int(part) for part in key.split(":")[1].split(".")),
        reverse=True,
    )
    if not scopes:
        return None
    return unit_reference(set_number, scopes[0].split(":")[1], character_id)


@lru_cache(maxsize=1)
def _identities() -> dict[str, object]:
    return dict(json.loads(IDENTITY_PATH.read_text(encoding="utf-8")))


@lru_cache(maxsize=256)
def identity_scope(set_number: int, patch: str | None) -> dict[str, object]:
    scopes = [key for key in _identities() if key.startswith(f"{set_number}:")]
    if patch and re.fullmatch(r"\d+\.\d+", patch):
        scopes = [key for key in scopes if key.split(":")[1].rsplit(".", 1)[0] == patch]
    if not scopes:
        return {}
    key = max(scopes, key=lambda key: tuple(map(int, key.split(":")[1].split("."))))
    value = _identities()[key]
    return value if isinstance(value, dict) else {}


def display_name(kind: str, identifier: str, set_number: int, patch: str | None) -> str:
    entries = identity_scope(set_number, patch).get(kind)
    if isinstance(entries, dict) and isinstance(entries.get(identifier), str):
        return str(entries[identifier])
    return observation_name(identifier, set_number)


def catalog_fingerprint() -> str:
    """Reviewed content, not file modification time; changes require explicit rebuild."""
    return content_hash(
        {
            "units": _catalog(),
            "identities": _identities(),
            "equipment_policy": POLICY_VERSION,
            "item_families": {key: sorted(values) for key, values in FAMILIES.items()},
        }
    )
