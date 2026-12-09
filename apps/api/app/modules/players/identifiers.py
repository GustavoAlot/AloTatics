"""Scoped display-name resolution. Never rewrite canonical IDs or guess close spellings."""

import re
import unicodedata
from collections.abc import Iterable

from app.modules.players.schemas import CharacterResolution


def observation_name(value: str, set_number: int) -> str:
    label = re.sub(r"^(?:(?:TFT(?:Set)?\d*|DA)(?:_\d+)?_|(?:Trait|Item)_)+", "", value)
    if value.startswith("DA_"):
        label = re.sub(rf"{set_number}(?=_|$)", "", label)
    label = re.sub(r"([a-z\d])([A-Z])", r"\1 \2", label).replace("_", " ")
    label = " ".join(label.split())
    return label if 0 < len(label) <= 80 else "Nome indisponível"


def name_key(value: str) -> str:
    if any(
        not (char.isalnum() or char.isspace() or char in "'._/-&’‘" or unicodedata.combining(char))
        for char in value
    ):
        return ""
    return "".join(
        char
        for char in unicodedata.normalize("NFKD", value).casefold()
        if char.isalnum() and not unicodedata.combining(char)
    )


def resolve_character(entries: Iterable[tuple[str, str]], requested: str) -> CharacterResolution:
    catalog = dict(entries)
    if len(catalog) > 4096:
        raise ValueError("Scoped identifier catalog exceeds its bounded size")
    if requested in catalog:
        return CharacterResolution(requested=requested, status="exact_id", character_id=requested)
    key = name_key(requested)
    candidates = sorted(
        identifier
        for identifier, label in catalog.items()
        if identifier.casefold() == requested.strip().casefold()
        or (key and name_key(label) == key and label != "Nome indisponível")
    )
    if len(candidates) == 1:
        return CharacterResolution(
            requested=requested, status="resolved_name", character_id=candidates[0]
        )
    return CharacterResolution(
        requested=requested,
        status="ambiguous" if candidates else "not_found",
        candidate_ids=candidates[:5],
        more_candidates=len(candidates) > 5,
    )
