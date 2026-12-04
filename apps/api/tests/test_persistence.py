import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app.core.config import Settings
from app.core.errors import AppError
from app.infrastructure.database import Base, Database, migrate
from app.modules.players.models import MatchRow, PlayerRow
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import Match, ResolvedPlayer, SyncRequest
from app.modules.players.service import SyncService


def test_versioned_migration_is_repeatable_and_file_data_survives_restart(tmp_path: Path) -> None:
    path = f"sqlite+pysqlite:///{(tmp_path / 'matches.db').as_posix()}"
    first = Database(path)
    provider = DemoMatchProvider()
    migrate(first.engine)
    resolved = ResolvedPlayer(profile=provider.players[0], puuid="demo-luna")
    repository = MatchRepository(first)
    assert repository.save(resolved, provider.matches["demo-luna"], 20).new_matches == 20
    assert repository.save(resolved, provider.matches["demo-luna"], 20).new_matches == 0
    first.close()
    second = Database(path)
    migrate(second.engine)
    profile, matches, _, _ = MatchRepository(second).load("demo-luna")
    assert profile.source == "demo"
    assert len(matches) == 20
    assert len({match.id for match in matches}) == 20
    second.close()


def test_failure_halfway_through_sync_does_not_write_partial_snapshots() -> None:
    database = Database("sqlite+pysqlite:///:memory:")
    migrate(database.engine)
    repository = MatchRepository(database)
    demo = DemoMatchProvider()

    class FailingProvider:
        async def get_player(self, game_name: str, tag_line: str, region: str) -> ResolvedPlayer:
            return ResolvedPlayer(profile=demo.players[0], puuid="demo-luna")

        async def get_matches(self, puuid: str, limit: int) -> list[str]:
            return ["complete", "fails"]

        async def get_match_details(self, match_id: str, puuid: str) -> Match:
            if match_id == "fails":
                raise AppError(503, "provider_unavailable", "Serviço indisponível.")
            return demo.matches["demo-luna"][0]

    service = SyncService(repository, {"demo": FailingProvider()}, Settings(_env_file=None))
    with pytest.raises(AppError):
        asyncio.run(service.sync(SyncRequest(game_name="Luna Estratégica", tag_line="DEMO")))
    assert repository.players("demo") == []
    database.close()


def test_postgresql_schema_compiles_without_a_database_server() -> None:
    # Compilation only; this does not claim a live PostgreSQL integration was tested.
    for table in Base.metadata.sorted_tables:
        sql = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        assert "CREATE TABLE" in sql
        assert table.name in sql


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="No PostgreSQL test server configured"
)
def test_live_postgresql_migration_and_repository_roundtrip() -> None:
    database = Database(os.environ["TEST_DATABASE_URL"])
    provider = DemoMatchProvider()
    player = provider.players[0].model_copy(update={"id": f"test-{uuid4()}"})
    try:
        migrate(database.engine)
        repository = MatchRepository(database)
        result = repository.save(
            ResolvedPlayer(profile=player, puuid="test-puuid"),
            provider.matches["demo-luna"][:2],
            10,
        )
        assert result.new_matches == 2
        assert repository.load(player.id)[0].source == "demo"
        assert len(repository.load(player.id)[1]) == 2
    finally:
        with database.sessions.begin() as session:
            session.execute(delete(MatchRow).where(MatchRow.player_id == player.id))
            session.execute(delete(PlayerRow).where(PlayerRow.id == player.id))
        database.close()
