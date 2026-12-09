"""Enforce the current single-writer architecture across processes, not just asyncio tasks."""

import sys
from pathlib import Path
from typing import BinaryIO, Literal

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine


class RuntimeLease:
    def __init__(self, engine: Engine, role: Literal["api", "meta-worker"] = "api"):
        self.engine = engine
        self.role = role
        self.lock_id = 719635142410 if role == "api" else 719635142411
        self.file: BinaryIO | None = None
        self.connection: Connection | None = None

    def acquire(self) -> None:
        if self.engine.dialect.name == "postgresql":
            connection = self.engine.connect()
            try:
                if not connection.scalar(
                    text("SELECT pg_try_advisory_lock(:key)"), {"key": self.lock_id}
                ):
                    raise RuntimeError("Another AloTactics API is using this database")
                connection.commit()
            except BaseException:
                connection.close()
                raise
            self.connection = connection
            return
        database = self.engine.url.database
        if not database or ":memory:" in database:
            return  # Each normal in-memory test database is isolated already.
        path = Path(database).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        suffix = ".server.lock" if self.role == "api" else ".meta-worker.lock"
        stream = path.with_name(path.name + suffix).open("a+b")
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if sys.platform == "win32":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            stream.close()
            raise RuntimeError("Another AloTactics API is using this database") from None
        self.file = stream

    def close(self) -> None:
        if self.file is not None:
            try:
                self.file.seek(0)
                if sys.platform == "win32":
                    import msvcrt

                    msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
            finally:
                self.file.close()  # POSIX flock is released when the descriptor closes.
                self.file = None
        if self.connection is not None:
            try:
                self.connection.execute(
                    text("SELECT pg_advisory_unlock(:key)"), {"key": self.lock_id}
                )
                self.connection.commit()
            finally:
                self.connection.close()
                self.connection = None
