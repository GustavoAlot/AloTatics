"""One bounded offline pass; no LLM, provider calls or player identities."""

import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from app.core.provenance import content_hash
from app.modules.analytics.observations import item_record_count
from app.modules.meta.contexts import contextual_definitions
from app.modules.meta.schemas import ReferenceSample
from app.modules.meta.statistics import GroupAccumulator
from app.modules.players.catalog import reviewed_unit_reference
from app.modules.players.identifiers import observation_name
from app.modules.players.schemas import AnonymousBoard, AnonymousLobby, Trait, Unit

ALGORITHM = "equipped-core-trait-v1-stats-v3"
MAX_GROUP_ROWS = 500_000
MATERIALIZE_SECONDS = 60


def composition_definition(
    units: list[Unit], traits: list[Trait], set_number: int
) -> dict[str, Any] | None:
    """The same persisted v1 key for reference boards and scoped personal comparisons."""
    if not units:
        return None
    anchor = sorted(
        units, key=lambda unit: (-item_record_count(unit), -unit.tier, unit.character_id)
    )[0]
    active = sorted(
        (t for t in traits if t.tier_current > 0),
        key=lambda t: (-t.num_units, -t.tier_current, t.name),
    )
    trait = active[0].name if active else None
    name = observation_name(anchor.character_id, set_number)
    label = f"{name} · {observation_name(trait, set_number)}" if trait else name
    return {
        "character_id": anchor.character_id,
        "stars": 0,
        "cost": None,
        "label": label,
        "trait": trait,
    }


def definitions(board: AnonymousBoard, lobby: AnonymousLobby) -> list[tuple[str, dict[str, Any]]]:
    result: list[tuple[str, dict[str, Any]]] = []
    for unit in board.units:
        reference = reviewed_unit_reference(lobby.set_number, lobby.patch, unit.character_id)
        base = {
            "character_id": unit.character_id,
            "label": observation_name(unit.character_id, lobby.set_number),
            "cost": reference.cost if reference else None,
        }
        result.extend(("champions", {**base, "stars": stars}) for stars in (0, unit.tier))
        if item_record_count(unit):
            result.append(
                (
                    "builds",
                    {
                        **base,
                        "stars": unit.tier,
                        "item_names": sorted(unit.item_names),
                        "item_ids": sorted(unit.item_ids),
                    },
                )
            )
        # Names/IDs can encode the same slots: never add both lists as separate items.
        item_keys = (
            list(dict.fromkeys(unit.item_names))
            if unit.item_names
            else [f"id:{value}" for value in dict.fromkeys(unit.item_ids)]
        )
        for item in item_keys:
            result.append(
                (
                    "items",
                    {
                        **base,
                        "stars": unit.tier,
                        "item_names": [item] if not item.startswith("id:") else [],
                        "item_ids": [int(item[3:])] if item.startswith("id:") else [],
                    },
                )
            )
    composition = composition_definition(board.units, board.traits, lobby.set_number)
    if composition is not None:
        result.append(("compositions", composition))
    return result


def materialize(
    games: list[tuple[str, str, AnonymousLobby]],
    seeds_selected: int,
) -> tuple[ReferenceSample, list[dict[str, Any]], dict[str, object]]:
    deadline = perf_counter() + MATERIALIZE_SECONDS

    def check_deadline() -> None:
        if perf_counter() >= deadline:
            raise TimeoutError("Reference materialization exceeded its execution bound")

    if not games or len(games) > 1000:
        raise ValueError("Reference sample requires 1–1000 unique complete lobbies")
    games = sorted(games, key=lambda item: (-item[2].played_at.timestamp(), item[0]))
    first = games[0][2]
    if len({key for key, _, _ in games}) != len(games) or any(
        lobby.queue_id != 1100 or lobby.set_number != first.set_number or lobby.patch != first.patch
        for _, _, lobby in games
    ):
        raise ValueError("Reference cannot mix duplicate games, sets, patches or queues")
    if any(
        len(board.units) > 64
        or len(board.traits) > 128
        or any(max(len(u.item_names), len(u.item_ids)) > 16 for u in board.units)
        for _, _, lobby in games
        for board in lobby.boards
    ):
        raise ValueError("Reference board exceeds bounded grouping inputs")
    lineage: dict[str, object] = {
        "algorithm": ALGORITHM,
        "games": [{"key": key, "hash": digest} for key, digest, _ in games],
    }
    digest = content_hash(lineage)
    snapshot_id = content_hash({"source": digest, "seeds": seeds_selected})
    split = (len(games) + 1) // 2
    groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    accumulators: dict[tuple[str, str, str], GroupAccumulator] = {}
    cores = []
    universes: dict[str, set[str]] = defaultdict(set)
    for _, _, lobby in games:
        check_deadline()
        game_cores = []
        for board in lobby.boards:
            core = composition_definition(board.units, board.traits, lobby.set_number)
            key = content_hash({"view": "compositions", "definition": core}) if core else None
            game_cores.append((core, key))
            if key is not None:
                universes[key].update(unit.character_id for unit in board.units)
                if len(universes[key]) > 128:
                    raise ValueError("Composition unit universe exceeds the bounded limit")
        cores.append(game_cores)
    for index, (_, _, lobby) in enumerate(games):
        check_deadline()
        window = "recent" if index < split else "previous"
        contests = Counter(key for _, key in cores[index] if key is not None)
        game_histograms: dict[tuple[str, str], list[int]] = {}
        game_details: dict[tuple[str, str], dict[str, Any]] = {}
        for board, (core, core_key) in zip(lobby.boards, cores[index], strict=True):
            legacy = definitions(board, lobby)
            additional = contextual_definitions(
                board,
                lobby.set_number,
                core,
                core_key,
                universes[core_key] if core_key else set(),
                legacy,
                contests[core_key] if core_key else 0,
            )
            seen: set[tuple[str, str]] = set()
            for view, details in [*legacy, *additional]:
                key = content_hash({"view": view, "definition": details})
                if (view, key) in seen:
                    continue
                seen.add((view, key))
                local_key = (view, key)
                if local_key not in game_histograms:
                    game_histograms[local_key] = [0] * 8
                    stored_details = dict(details)
                    if view == "compositions":
                        stored_details["units"] = sorted(u.character_id for u in board.units)
                    game_details[local_key] = stored_details
                game_histograms[local_key][board.placement - 1] += 1
        for (view, key), histogram in game_histograms.items():
            details = game_details[(view, key)]
            for target in ("all", window):
                identity = (view, target, key)
                if identity not in groups:
                    if len(groups) >= MAX_GROUP_ROWS:
                        raise ValueError("Reference exceeds bounded aggregate rows")
                    groups[identity] = {
                        "snapshot_id": snapshot_id,
                        "view": view,
                        "window": target,
                        "key": key,
                        "character_id": details.get("character_id"),
                        "stars": details["stars"],
                        "cost": details.get("cost"),
                        "count": 0,
                        "placement_sum": 0,
                        "wins": 0,
                        "top_four": 0,
                        "details": dict(details),
                    }
                    accumulators[identity] = GroupAccumulator()
                row = groups[identity]
                row["count"] += sum(histogram)
                row["placement_sum"] += sum((i + 1) * n for i, n in enumerate(histogram))
                row["wins"] += histogram[0]
                row["top_four"] += sum(histogram[:4])
                accumulators[identity].add_game(histogram)
    for index, (identity, row) in enumerate(groups.items()):
        if index % 1000 == 0:
            check_deadline()
        row["details"]["statistics"] = accumulators[identity].statistics().model_dump(mode="json")
    patch_known = bool(re.fullmatch(r"\d+\.\d+", first.patch))
    sample = ReferenceSample(
        snapshot_id=snapshot_id,
        set_number=first.set_number,
        patch=first.patch if patch_known else None,
        patch_known=patch_known,
        game_count=len(games),
        board_count=len(games) * 8,
        recent_boards=split * 8,
        previous_boards=(len(games) - split) * 8,
        oldest_game_at=games[-1][2].played_at,
        newest_game_at=first.played_at,
        computed_at=datetime.now(UTC),
        seeds_selected=seeds_selected,
        algorithm=ALGORITHM,
        statistics_version=3,
        source_hash=digest,
    )
    return sample, list(groups.values()), lineage


def partition(
    games: list[tuple[str, str, AnonymousLobby]],
) -> list[list[tuple[str, str, AnonymousLobby]]]:
    scopes: dict[tuple[int, str], list[tuple[str, str, AnonymousLobby]]] = defaultdict(list)
    for row in games:
        scopes[(row[2].set_number, row[2].patch)].append(row)
    return sorted(scopes.values(), key=lambda rows: max(r[2].played_at for r in rows))
