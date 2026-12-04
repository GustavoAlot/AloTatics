"""Create a NEW fixture-only SQLite database. Never copies or resets the owner's DB."""

import argparse
from pathlib import Path

from app.core.config import Settings
from app.infrastructure.database import Database, migrate
from app.modules.demo.service import assert_public_database
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import ResolvedPlayer


def prepare(path: Path) -> None:
    path = path.resolve()
    if path.exists():
        raise ValueError("Choose a new file; existing databases are never overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = Database(f"sqlite+pysqlite:///{path.as_posix()}")
    try:
        migrate(db.engine)
        provider = DemoMatchProvider()
        repository = MatchRepository(db)
        for player in provider.players:
            repository.save(
                ResolvedPlayer(profile=player, puuid=f"fixture-{player.id}"),
                provider.matches[player.id],
                50,
            )
        assert_public_database(db, frozenset(p.id for p in provider.players))
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    args = parser.parse_args()
    # Do not allow the default development database or a configured private DB as target.
    configured = Settings().resolved_database_url
    if f"sqlite+pysqlite:///{args.database.resolve().as_posix()}" == configured:
        parser.error("Choose an isolated public demo database")
    prepare(args.database)
    print(
        "Prepared a new fixture-only database; no provider calls or private data copied."
    )


if __name__ == "__main__":
    main()
