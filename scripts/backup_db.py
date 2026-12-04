"""Consistent SQLite backups and non-destructive restore drills. No dotenv or network access."""

import argparse
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def inspect_database(path: Path) -> dict[str, object]:
    with closing(
        sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    ) as connection:
        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Database integrity check failed")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Database has unresolved foreign-key violations")
        revision = connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()[0]
        names = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        counts = {
            name: connection.execute(
                'SELECT count(*) FROM "' + name.replace('"', '""') + '"'
            ).fetchone()[0]
            for name in names
        }
    return {"schema": revision, "rows": counts}


def manifest_path(path: Path) -> Path:
    return path.with_name(path.name + ".manifest.json")


def create_backup(
    source: Path, output: Path, *, timeout_seconds: float = 60
) -> dict[str, object]:
    source, output = source.resolve(), output.resolve()
    if not source.is_file() or source == output:
        raise ValueError("Select an existing source and a different new output path")
    if output.exists() or manifest_path(output).exists():
        raise ValueError("Output already exists; no file was replaced")
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    deadline = monotonic() + timeout_seconds

    def progress(status: int, remaining: int, total: int) -> None:
        if monotonic() > deadline:
            raise TimeoutError("Backup exceeded the allowed duration")

    # A backup is usable only after its manifest is written successfully.
    with (
        closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original,
        closing(sqlite3.connect(output)) as destination,
    ):
        original.backup(destination, pages=256, sleep=0.05, progress=progress)
        destination.commit()
    contents = inspect_database(output)
    result = {
        "version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "sha256": digest(output),
        **contents,
    }
    descriptor = os.open(
        manifest_path(output), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    return result


def verify_backup(source: Path) -> dict[str, object]:
    metadata = json.loads(manifest_path(source).read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or metadata.get("version") != 1:
        raise ValueError("Unsupported backup manifest")
    if metadata.get("sha256") != digest(source):
        raise ValueError("Backup checksum mismatch")
    actual = inspect_database(source)
    if actual != {"schema": metadata.get("schema"), "rows": metadata.get("rows")}:
        raise ValueError("Backup schema/row-count verification failed")
    return metadata


def restore_backup(source: Path, output: Path) -> dict[str, object]:
    expected = verify_backup(source)
    restored = create_backup(source, output)
    if restored["schema"] != expected["schema"] or restored["rows"] != expected["rows"]:
        raise ValueError("Restore validation failed")
    return restored


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create", "verify", "restore"])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "verify":
            verify_backup(args.source)
        else:
            if args.output is None:
                parser.error(
                    "--output must name a new file; existing databases are never replaced"
                )
            if args.action == "create":
                create_backup(args.source, args.output)
            else:
                restore_backup(args.source, args.output)
        print(json.dumps({"status": "ok", "action": args.action}))
        return 0
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
        print(
            json.dumps(
                {
                    "status": "failed",
                    "action": args.action,
                    "message": "Check the source, manifest and new output path; no existing file was replaced.",
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
