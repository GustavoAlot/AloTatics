"""Bounded-RAM reference materialization; temporary disk state is never a published dataset."""

import hashlib
import json
import sqlite3
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Any

from app.core.provenance import content_hash
from app.modules.meta.aggregate import ALGORITHM, composition_definition, definitions
from app.modules.meta.contexts import contextual_definitions
from app.modules.meta.schemas import ReferenceSample
from app.modules.meta.statistics import GroupAccumulator
from app.modules.players.catalog import catalog_fingerprint
from app.modules.players.schemas import AnonymousLobby

SourceGame = tuple[str, str, AnonymousLobby]
MOMENTS = [
    *(f"h{i}" for i in range(8)),
    "games",
    "n2",
    "s2",
    "ns",
    "cross_n2",
    "cross_s2",
    "cross_ns",
    "covered",
]


class PreparedReference(AbstractContextManager["PreparedReference"]):
    """One disposable scratch DB, bounded page cache and streaming publication iterators."""

    def __init__(
        self,
        *,
        max_rows: int = 500_000,
        timeout_seconds: float = 60,
        fence: Callable[[], None] | None = None,
    ):
        self.directory = TemporaryDirectory(prefix="alotactics-reference-")
        self.connection = sqlite3.connect(Path(self.directory.name) / "groups.db")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode=OFF")
        self.connection.execute("PRAGMA synchronous=OFF")
        self.connection.execute("PRAGMA temp_store=FILE")
        self.connection.execute("PRAGMA cache_size=-8192")
        self.connection.execute(
            "CREATE TABLE groups(view TEXT, window TEXT, key TEXT, definition TEXT, "
            "core_key TEXT, present INTEGER, "
            + ",".join(f"{field} INTEGER NOT NULL" for field in MOMENTS)
            + ", PRIMARY KEY(view,window,key)) WITHOUT ROWID"
        )
        self.connection.execute("CREATE INDEX core_units ON groups(view,window,core_key,present)")
        self.connection.execute(
            "CREATE TABLE sources(key TEXT PRIMARY KEY, hash TEXT, played_at REAL)"
        )
        self.max_rows = max_rows
        self.deadline = perf_counter() + timeout_seconds
        self.fence = fence
        self.next_fence = 0.0
        self.sample: ReferenceSample
        self.lineage: dict[str, object] = {}
        names = ["view", "window", "key", "definition", "core_key", "present", *MOMENTS]
        self.upsert = (
            "INSERT INTO groups("
            + ",".join(names)
            + ") VALUES("
            + ",".join("?" for _ in names)
            + ") ON CONFLICT(view,window,key) DO UPDATE SET "
            + ",".join(f"{field}={field}+excluded.{field}" for field in MOMENTS)
        )

    def __exit__(self, *args: object) -> None:
        self.connection.close()
        self.directory.cleanup()

    def check(self) -> None:
        if perf_counter() >= self.deadline:
            raise TimeoutError("Reference calculation exceeded its bounded execution time")
        if self.fence and perf_counter() >= self.next_fence:
            self.fence()
            self.next_fence = perf_counter() + 0.5
        if self.connection.execute("SELECT count(*) FROM groups").fetchone()[0] > self.max_rows:
            raise ValueError("Reference calculation exceeded its group budget")

    def compute(
        self, games: Iterable[SourceGame], game_count: int, seeds: int
    ) -> "PreparedReference":
        if not 1 <= game_count <= 100_000:
            raise ValueError("Reference calculation requires 1–100000 explicitly selected games")
        split = (game_count + 1) // 2
        source_hash = hashlib.sha256()
        first: AnonymousLobby | None = None
        last: AnonymousLobby | None = None
        order: tuple[float, str] | None = None
        seen_count = 0
        for index, (key, digest, lobby) in enumerate(games):
            self.check()
            if index >= game_count or lobby.queue_id != 1100:
                raise ValueError("Reference source count or queue changed")
            current = (-lobby.played_at.timestamp(), key)
            if order is not None and current < order:
                raise ValueError("Reference sources must be ordered by time descending and key")
            order = current
            if first is None:
                first = lobby
            if lobby.set_number != first.set_number or lobby.patch != first.patch:
                raise ValueError("Reference cannot mix sets or versions")
            if any(
                len(board.units) > 64
                or len(board.traits) > 128
                or any(max(len(u.item_ids), len(u.item_names)) > 16 for u in board.units)
                for board in lobby.boards
            ):
                raise ValueError("Reference board exceeds bounded inputs")
            self.connection.execute(
                "INSERT INTO sources VALUES(?,?,?)", (key, digest, lobby.played_at.timestamp())
            )
            source_hash.update((content_hash({"key": key, "hash": digest}) + "\n").encode())
            self._game(lobby, "recent" if index < split else "previous")
            seen_count += 1
            last = lobby
        if first is None or last is None or seen_count != game_count:
            raise ValueError("Reference source set is incomplete")
        self._complements()
        self.check()
        self.connection.commit()
        self.lineage = {
            "algorithm": ALGORITHM,
            "materializer": "disk-moments-v1",
            "source_count": game_count,
            "source_digest": source_hash.hexdigest(),
            "catalog_hash": catalog_fingerprint(),
        }
        fingerprint = content_hash(self.lineage)
        import re

        known_patch = bool(re.fullmatch(r"\d+\.\d+", first.patch))
        self.sample = ReferenceSample(
            snapshot_id=content_hash({"source": fingerprint, "seeds": seeds}),
            set_number=first.set_number,
            patch=first.patch if known_patch else None,
            patch_known=known_patch,
            game_count=game_count,
            board_count=game_count * 8,
            recent_boards=split * 8,
            previous_boards=(game_count - split) * 8,
            oldest_game_at=last.played_at,
            newest_game_at=first.played_at,
            computed_at=datetime.now(UTC),
            seeds_selected=seeds,
            algorithm=ALGORITHM,
            statistics_version=3,
            materialization_version=4,
            source_hash=fingerprint,
            catalog_hash=self.lineage["catalog_hash"],
        )
        return self

    def _game(self, lobby: AnonymousLobby, window: str) -> None:
        cores = [
            composition_definition(board.units, board.traits, lobby.set_number)
            for board in lobby.boards
        ]
        keys = [
            content_hash({"view": "compositions", "definition": core}) if core else None
            for core in cores
        ]
        contests = Counter(key for key in keys if key is not None)
        local: dict[tuple[str, str], tuple[dict[str, Any], list[int]]] = {}
        for board, core, key in zip(lobby.boards, cores, keys, strict=True):
            legacy = definitions(board, lobby)
            extra = contextual_definitions(
                board,
                lobby.set_number,
                core,
                key,
                {unit.character_id for unit in board.units},
                legacy,
                contests[key] if key else 0,
            )
            seen = set()
            for view, definition in [*legacy, *extra]:
                identity = (view, content_hash({"view": view, "definition": definition}))
                if identity in seen:
                    continue
                seen.add(identity)
                if identity not in local:
                    details = dict(definition)
                    if view == "compositions":
                        details["units"] = sorted(unit.character_id for unit in board.units)
                    local[identity] = (details, [0] * 8)
                local[identity][1][board.placement - 1] += 1
        records = []
        for (view, key), (definition, histogram) in local.items():
            n = sum(histogram)
            total = sum((i + 1) * count for i, count in enumerate(histogram))
            cross = [0, 0, 0, 0]
            if view == "composition_units":
                core_histogram = local[("compositions", definition["composition_key"])][1]
                core_n = sum(core_histogram)
                core_sum = sum((i + 1) * count for i, count in enumerate(core_histogram))
                cross = [
                    core_n * n,
                    core_sum * total,
                    core_n * total + n * core_sum,
                    int(core_n == n),
                ]
            for target in ("all", window):
                records.append(
                    (
                        view,
                        target,
                        key,
                        json.dumps(definition, separators=(",", ":")),
                        definition.get("composition_key"),
                        definition.get("unit_present"),
                        *histogram,
                        1,
                        n * n,
                        total * total,
                        n * total,
                        *cross,
                    )
                )
        self.connection.executemany(self.upsert, records)

    def _complements(self) -> None:
        self.connection.execute(
            "CREATE TEMP TABLE unit_keys AS SELECT key,definition,core_key FROM groups "
            "WHERE view='composition_units' AND window='all' AND present=1"
        )
        limit = self.connection.execute(
            "SELECT max(n) FROM (SELECT count(*) n FROM unit_keys GROUP BY core_key)"
        ).fetchone()[0]
        if limit is not None and limit > 128:
            raise ValueError("Composition unit universe exceeds its bounded size")
        for index, unit in enumerate(self.connection.execute("SELECT * FROM unit_keys")):
            if index % 100 == 0:
                self.check()
            definition = json.loads(unit["definition"])
            definition["unit_present"] = False
            key = content_hash({"view": "composition_units", "definition": definition})
            for window in ("all", "recent", "previous"):
                core = self.connection.execute(
                    "SELECT * FROM groups WHERE view='compositions' AND window=? AND key=?",
                    (window, unit["core_key"]),
                ).fetchone()
                if core is None:
                    continue
                present = self.connection.execute(
                    "SELECT * FROM groups WHERE view='composition_units' AND window=? AND key=?",
                    (window, unit["key"]),
                ).fetchone()
                p = {name: present[name] if present is not None else 0 for name in MOMENTS}
                hist = [core[f"h{i}"] - p[f"h{i}"] for i in range(8)]
                if not sum(hist):
                    continue
                values = [
                    *hist,
                    core["games"] - p["covered"],
                    core["n2"] + p["n2"] - 2 * p["cross_n2"],
                    core["s2"] + p["s2"] - 2 * p["cross_s2"],
                    core["ns"] + p["ns"] - p["cross_ns"],
                    0,
                    0,
                    0,
                    0,
                ]
                self.connection.execute(
                    self.upsert,
                    (
                        "composition_units",
                        window,
                        key,
                        json.dumps(definition, separators=(",", ":")),
                        unit["core_key"],
                        False,
                        *values,
                    ),
                )

    def rows(self) -> Iterator[dict[str, Any]]:
        for index, row in enumerate(
            self.connection.execute("SELECT * FROM groups ORDER BY view,window,key")
        ):
            if index % 1000 == 0:
                self.check()
            histogram = [row[f"h{i}"] for i in range(8)]
            accumulator = GroupAccumulator(histogram, row["games"], row["n2"], row["s2"], row["ns"])
            details = json.loads(row["definition"])
            details["statistics"] = accumulator.statistics().model_dump(mode="json")
            yield {
                "snapshot_id": self.sample.snapshot_id,
                "view": row["view"],
                "window": row["window"],
                "key": row["key"],
                "character_id": details.get("character_id"),
                "stars": details["stars"],
                "cost": details.get("cost"),
                "composition_key": details.get("composition_key"),
                "trait_id": details.get("trait"),
                "unit_present": details.get("unit_present"),
                "count": sum(histogram),
                "placement_sum": sum((i + 1) * n for i, n in enumerate(histogram)),
                "wins": histogram[0],
                "top_four": sum(histogram[:4]),
                "details": details,
            }

    def sources(self) -> Iterator[dict[str, Any]]:
        for row in self.connection.execute("SELECT * FROM sources ORDER BY played_at DESC,key"):
            yield {
                "snapshot_id": self.sample.snapshot_id,
                "source_key": row["key"],
                "source_hash": row["hash"],
                "played_at": row["played_at"],
            }
