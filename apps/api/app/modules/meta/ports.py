from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal, Protocol

from app.modules.players.schemas import AnonymousLobby

RequestPermit = Callable[[], Awaitable[None]]


@dataclass(frozen=True)
class RankedSeed:
    # Transient discovery identifiers; never persisted or exposed by the collector.
    puuid: str
    league_points: int
    tier: Literal["CHALLENGER", "GRANDMASTER", "MASTER"] = "CHALLENGER"


class MetaDataProvider(Protocol):
    async def seeds(self, permit: RequestPermit) -> list[RankedSeed]: ...
    async def match_ids(
        self, puuid: str, start_time: int, end_time: int, permit: RequestPermit, *, start: int = 0
    ) -> list[str]: ...
    async def lobby(self, match_id: str, permit: RequestPermit) -> AnonymousLobby | None: ...
