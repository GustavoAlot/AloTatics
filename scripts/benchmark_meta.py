"""Isolated owned synthetic reference workload. No .env, live providers or application DB."""

import argparse
import json
import os
import platform
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))


def peak_memory_mb() -> float | None:
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                (name, ctypes.c_size_t)
                for name in [
                    "peak",
                    "working",
                    "peak_paged",
                    "paged",
                    "peak_nonpaged",
                    "nonpaged",
                    "pagefile",
                    "peak_pagefile",
                ]
            ]

        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(Counters),
            wintypes.DWORD,
        ]
        if psapi.GetProcessMemoryInfo(
            kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb
        ):
            return round(counters.peak / 1024**2, 2)
        return None
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024**2 if sys.platform == "darwin" else 1024), 2)


def synthetic_games(count: int):
    from app.core.provenance import content_hash
    from app.modules.players.schemas import AnonymousBoard, AnonymousLobby, Trait, Unit

    now = datetime.now(UTC)
    for index in range(count):
        boards = []
        for placement in range(1, 9):
            rotation = (index + placement) % 24
            units = [
                Unit(
                    character_id=f"TFT99_Owned{(rotation + slot) % 24}",
                    tier=1 + (slot % 2),
                    item_names=[
                        f"Owned_Item{(index + slot + item) % 12}"
                        for item in range(3 if slot < 2 else 0)
                    ],
                )
                for slot in range(8)
            ]
            boards.append(
                AnonymousBoard(
                    placement=placement,
                    level=8,
                    units=units,
                    traits=[
                        Trait(
                            name=f"TFT99_OwnedTrait{index % 3}",
                            num_units=4,
                            tier_current=2,
                        )
                    ],
                )
            )
        lobby = AnonymousLobby(
            played_at=now - timedelta(seconds=index),
            patch="99.1",
            game_version="owned-synthetic-1",
            set_number=99,
            queue_id=1100,
            duration_seconds=1800,
            boards=boards,
        )
        yield f"owned-{index}", content_hash(lobby.model_dump(mode="json")), lobby


def main() -> int:
    from app.infrastructure.database import Database, migrate
    from app.modules.meta.publisher import ReferencePublisher
    from app.modules.meta.queries import MetaQueries
    from app.modules.meta.schemas import MetaQuery
    from app.modules.meta.streaming import PreparedReference

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=1000, choices=[100, 1000, 10000])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    started = perf_counter()
    with TemporaryDirectory(prefix="alotactics-benchmark-") as directory:
        path = Path(directory) / "reference.db"
        database = Database("sqlite+pysqlite:///" + path.as_posix())
        try:
            migrate(database.engine)
            computed = perf_counter()
            with PreparedReference(timeout_seconds=300) as prepared:
                prepared.compute(synthetic_games(args.games), args.games, 1)
                compute_seconds = perf_counter() - computed
                scratch_bytes = sum(
                    file.stat().st_size
                    for file in Path(prepared.directory.name).iterdir()
                )
                publishing = perf_counter()
                sample, groups = ReferencePublisher(database).publish(
                    prepared, "99.1", {"kind": "owned_synthetic_benchmark"}
                )
                publish_seconds = perf_counter() - publishing
            query_started = perf_counter()
            queries = MetaQueries(database)
            for view in [
                "champions",
                "builds",
                "composition_units",
                "traits",
                "contestation",
            ]:
                report = queries.report(
                    99, "99.1", MetaQuery(view=view), snapshot_id=sample.snapshot_id
                )
                assert report.status == "ok"
            query_seconds = perf_counter() - query_started
        finally:
            database.close()
        result = {
            "kind": "owned_synthetic_not_regional_capacity",
            "games": args.games,
            "boards": args.games * 8,
            "units_per_board": 8,
            "unique_units": 24,
            "unique_items": 12,
            "group_window_rows": groups,
            "compute_seconds": round(compute_seconds, 3),
            "publish_seconds": round(publish_seconds, 3),
            "five_queries_seconds": round(query_seconds, 3),
            "total_seconds": round(perf_counter() - started, 3),
            "peak_process_memory_mb": peak_memory_mb(),
            "scratch_mb": round(scratch_bytes / 1024**2, 2),
            "published_db_mb": round(path.stat().st_size / 1024**2, 2),
            "python": platform.python_version(),
            "os": platform.system(),
            "network_calls": 0,
        }
        rendered = json.dumps(result, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
