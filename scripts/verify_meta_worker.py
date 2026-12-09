"""Rebuild an explicitly selected saved reference in a NEW SQLite backup using the real worker.

No provider credentials, network requests or writes to the source application database.
"""

import argparse
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.backup_db import create_backup


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--verify-existing",
        action="store_true",
        help="Verify a completed drill in its existing output; no new worker request",
    )
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if source == output or not source.is_file():
        raise ValueError("Source and new backup must be distinct files")
    if not args.verify_existing:
        create_backup(source, output)
    elif not output.is_file():
        raise ValueError("The prior drill output does not exist")
    from app.infrastructure.database import Database, migrate
    from app.modules.meta.jobs import MetaJobs

    database = Database("sqlite+pysqlite:///" + output.as_posix())
    migrate(database.engine)
    with sqlite3.connect(source) as connection:
        prior = connection.execute(
            "SELECT id,payload FROM meta_snapshots WHERE state='published' ORDER BY computed_at DESC LIMIT 1"
        ).fetchone()
        if prior is None:
            raise ValueError("The source has no saved published reference")
        sample = json.loads(prior[1])
    started = perf_counter()
    if args.verify_existing:
        completed = next(
            job
            for job in MetaJobs(database).recent()
            if job.kind == "rebuild" and job.status == "complete"
        )
        database.close()
    else:
        job = MetaJobs(database).enqueue(
            "rebuild", {"set_number": sample["set_number"], "patch": sample["patch"]}
        )
        database.close()
        environment = {
            **os.environ,
            "APP_ENV": "development",
            "DATA_PROVIDER": "demo",
            "DATABASE_URL": "sqlite+pysqlite:///" + output.as_posix(),
            "META_EXECUTION_MODE": "worker",
            "ENABLE_RIOT_INTEGRATION": "false",
            "RIOT_API_KEY": "",
            "ENABLE_AI_GENERATION": "false",
            "GEMINI_API_KEY": "",
            "ENABLE_KNOWLEDGE_EMBEDDINGS": "false",
            "LOG_FILE": str(output.with_suffix(".log")),
        }
        child = subprocess.run(
            [sys.executable, str(ROOT / "scripts/run_meta_worker.py"), "--once"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            timeout=300,
            check=False,
        )
        # Never print child stderr or .env-derived exceptions.
        if child.returncode:
            raise RuntimeError(
                "Isolated worker failed; inspect the redacted worker log"
            )
        database = Database("sqlite+pysqlite:///" + output.as_posix())
        completed = MetaJobs(database).get(job.id)
        database.close()
    if completed.status != "complete" or not completed.result:
        raise RuntimeError(
            "Isolated job did not complete: " + str(completed.error_code)
        )
    current = completed.result["sample"]["snapshot_id"]
    with sqlite3.connect(output) as connection:
        connection.execute("PRAGMA temp_store=FILE")
        connection.execute("PRAGMA cache_size=-8192")
        connection.execute("ATTACH DATABASE ? AS original", (str(source),))
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM original.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        checked = 0
        for table in tables:
            columns = [
                row[1]
                for row in connection.execute(
                    f"PRAGMA original.table_info({quote(table)})"
                )
            ]
            fields = ",".join(quote(column) for column in columns)
            # Schema migration can add columns; every preexisting value must still exist.
            changed = connection.execute(
                f"SELECT EXISTS(SELECT {fields} FROM original.{quote(table)} EXCEPT SELECT {fields} FROM main.{quote(table)})"
            ).fetchone()[0]
            if changed:
                raise ValueError("A preexisting source row changed in " + table)
            checked += 1
        counts = [
            connection.execute(
                "SELECT count(*) FROM meta_stat_groups WHERE snapshot_id=?",
                (identifier,),
            ).fetchone()[0]
            for identifier in (prior[0], current)
        ]
        if counts[0] != counts[1]:
            raise ValueError("Group cardinality differs from the prior calculator")
        cursor = connection.execute(
            "SELECT a.count,a.placement_sum,a.wins,a.top_four,a.details,b.count,b.placement_sum,b.wins,b.top_four,b.details FROM meta_stat_groups a JOIN meta_stat_groups b ON a.view=b.view AND a.window=b.window AND a.key=b.key WHERE a.snapshot_id=? AND b.snapshot_id=?",
            (prior[0], current),
        )
        matched = 0
        for row in cursor:
            if row[:4] != row[5:9] or json.loads(row[4]) != json.loads(row[9]):
                raise ValueError("Saved group counters or statistical details changed")
            matched += 1
        if matched != counts[0]:
            raise ValueError("Some original groups are missing")
    result = {
        "status": "passed",
        "kind": "isolated_saved_reference_worker_rebuild",
        "games": sample["game_count"],
        "boards": sample["board_count"],
        "group_window_rows_compared": matched,
        "original_tables_preserved": checked,
        "elapsed_seconds": round(perf_counter() - started, 3),
        "worker_duration_ms": completed.result["duration_ms"],
        "source_database_untouched": True,
        "provider_calls": 0,
        "materialization_version": completed.result["sample"][
            "materialization_version"
        ],
    }
    output.with_suffix(".verification.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
