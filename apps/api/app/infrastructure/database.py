import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry, StaticPool


class Base(DeclarativeBase):
    pass


def _configure_sqlite(connection: sqlite3.Connection, _: ConnectionPoolEntry) -> None:
    # PRAGMA foreign_keys is connection-local and cannot change inside a transaction.
    previous = connection.autocommit
    connection.autocommit = True
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
        connection.execute("PRAGMA journal_mode=WAL")
    finally:
        connection.autocommit = previous


def make_engine(url: str, *, read_only: bool = False, immutable: bool = False) -> Engine:
    if immutable and not read_only:
        raise ValueError("Immutable mode requires read-only access")
    if read_only:
        from sqlalchemy.engine import make_url

        parsed = make_url(url)
        if parsed.drivername != "sqlite+pysqlite" or not parsed.database:
            raise ValueError("Read-only snapshot requires a SQLite file")
        path = Path(parsed.database).resolve(strict=True)
        engine = create_engine(
            "sqlite+pysqlite://",
            creator=lambda: sqlite3.connect(
                f"{path.as_uri()}?mode=ro" + ("&immutable=1" if immutable else ""),
                uri=True,
                check_same_thread=False,
            ),
            hide_parameters=True,
        )
        return engine
    if url.startswith("sqlite"):
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            hide_parameters=True,
            **({"poolclass": StaticPool} if ":memory:" in url else {}),
        )
        event.listen(engine, "connect", _configure_sqlite)
        return engine
    return create_engine(url, pool_pre_ping=True, hide_parameters=True)


def migrate(engine: Engine) -> None:
    from app.model_registry import register_models

    register_models()
    configuration = Config()
    configuration.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[2] / "migrations")
    )
    with engine.begin() as connection:
        configuration.attributes["connection"] = connection
        command.upgrade(configuration, "head")


class Database:
    def __init__(self, url: str, *, read_only: bool = False, immutable: bool = False):
        self.engine = make_engine(url, read_only=read_only, immutable=immutable)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)

    def close(self) -> None:
        self.engine.dispose()
