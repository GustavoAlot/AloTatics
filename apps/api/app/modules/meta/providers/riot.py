import re
from typing import Literal
from urllib.parse import quote

from pydantic import BaseModel, Field, ValidationError

from app.core.errors import AppError
from app.core.observability import emit_event
from app.modules.meta.ports import RankedSeed, RequestPermit
from app.modules.players.providers.normalize import normalize_lobby
from app.modules.players.providers.riot import RiotClient
from app.modules.players.schemas import AnonymousLobby


class LadderEntry(BaseModel):
    puuid: str = Field(min_length=1, max_length=200)
    leaguePoints: int = Field(ge=0, strict=True)


class Ladder(BaseModel):
    tier: Literal["CHALLENGER", "GRANDMASTER", "MASTER"]
    queue: str | None = None
    entries: list[LadderEntry] = Field(default_factory=list, max_length=50000)


class RiotMetaProvider:
    def __init__(self, client: RiotClient):
        self.client = client

    async def seeds(self, permit: RequestPermit) -> list[RankedSeed]:
        combined: dict[str, RankedSeed] = {}
        for tier in ("CHALLENGER", "GRANDMASTER", "MASTER"):
            for seed in await self.ladder(tier, permit):
                old = combined.get(seed.puuid)
                if old is None or seed.league_points > old.league_points:
                    combined[seed.puuid] = seed
        return sorted(combined.values(), key=lambda seed: (-seed.league_points, seed.puuid))

    async def ladder(self, tier: str, permit: RequestPermit) -> list[RankedSeed]:
        data = await self.client.get(
            f"/tft/league/v1/{tier.lower()}", routing="platform", before_request=permit
        )
        try:
            ladder = Ladder.model_validate(data)
            if ladder.tier != tier or (ladder.entries and ladder.queue != "RANKED_TFT"):
                raise ValueError("Unexpected ladder")
        except (ValueError, ValidationError) as error:
            fields = (
                sorted(
                    {
                        str(item["loc"][-1])
                        for item in error.errors(include_input=False)
                        if item["loc"]
                        and str(item["loc"][-1])
                        in {"puuid", "leaguePoints", "tier", "queue", "entries"}
                    }
                )
                if isinstance(error, ValidationError)
                else ["ladder_scope"]
            )
            emit_event(
                "meta_ladder_rejected",
                fields=fields,
                entries=len(data.get("entries", []))
                if isinstance(data, dict) and isinstance(data.get("entries"), list)
                else 0,
            )
            raise AppError(
                502, "meta_invalid_ladder", "A Riot retornou um ranking inválido."
            ) from None
        unique = {entry.puuid: entry.leaguePoints for entry in ladder.entries}
        return [
            RankedSeed(puuid, lp, tier=ladder.tier)
            for puuid, lp in sorted(unique.items(), key=lambda item: (-item[1], item[0]))
        ]

    async def match_ids(
        self, puuid: str, start_time: int, end_time: int, permit: RequestPermit, *, start: int = 0
    ) -> list[str]:
        data = await self.client.get(
            f"/tft/match/v1/matches/by-puuid/{quote(puuid, safe='')}/ids",
            {"start": start, "count": 100, "startTime": start_time, "endTime": end_time},
            before_request=permit,
        )
        if (
            not isinstance(data, list)
            or len(data) > 100
            or any(
                not isinstance(value, str) or not re.fullmatch(r"BR1_\d{1,30}", value)
                for value in data
            )
        ):
            raise AppError(502, "meta_invalid_matchlist", "A Riot retornou uma lista inválida.")
        return list(dict.fromkeys(data))

    async def lobby(self, match_id: str, permit: RequestPermit) -> AnonymousLobby | None:
        data = await self.client.get(
            f"/tft/match/v1/matches/{quote(match_id, safe='')}", before_request=permit
        )
        return normalize_lobby(data, match_id)
