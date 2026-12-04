import asyncio
from datetime import UTC, datetime

from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.players.ports import MatchDataProvider
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import SyncRequest, SyncResult


class SyncService:
    def __init__(
        self,
        repository: MatchRepository,
        providers: dict[str, MatchDataProvider],
        settings: Settings,
    ):
        self.repository = repository
        self.providers = providers
        self.settings = settings
        # One bounded sync at a time in this single-process local development service.
        self.lock = asyncio.Lock()

    async def sync(self, query: SyncRequest) -> SyncResult:
        if query.limit > self.settings.max_matches_per_sync:
            raise AppError(
                422,
                "sync_limit",
                f"O máximo configurado é {self.settings.max_matches_per_sync} partidas.",
            )
        async with self.lock:
            players = await run_in_threadpool(self.repository.players, query.provider)
            known = next(
                (
                    p
                    for p in players
                    if (p.game_name.casefold(), p.tag_line.casefold(), p.region)
                    == (query.game_name.casefold(), query.tag_line.casefold(), query.region)
                ),
                None,
            )
            if known:
                _, stored, timestamp, sync_limit = await run_in_threadpool(
                    self.repository.load, known.id
                )
                if (
                    datetime.now(UTC) - timestamp
                ).total_seconds() < self.settings.sync_cache_seconds and query.limit <= sync_limit:
                    return SyncResult(
                        player=known,
                        new_matches=0,
                        total_matches=len(stored),
                        cached=True,
                        synced_at=timestamp,
                    )
            provider = self.providers[query.provider]
            resolved = await provider.get_player(query.game_name, query.tag_line, query.region)
            try:
                _, stored, _, _ = await run_in_threadpool(self.repository.load, resolved.profile.id)
            except AppError as error:
                if error.status != 404:
                    raise
                stored = []
            existing_ids = {match.id for match in stored}
            ids = await provider.get_matches(resolved.puuid, query.limit)
            fetched = []
            for match_id in dict.fromkeys(ids):
                if match_id not in existing_ids:
                    fetched.append(await provider.get_match_details(match_id, resolved.puuid))
            # A complete batch is committed atomically; failed syncs preserve prior snapshots.
            return await run_in_threadpool(self.repository.save, resolved, fetched, query.limit)
