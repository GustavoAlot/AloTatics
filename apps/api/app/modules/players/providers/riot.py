"""Private Riot client: fixed routes, serial pacing, bounded retries and shared cooldowns."""

import asyncio
import logging
import math
import random
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from time import monotonic
from typing import Literal
from urllib.parse import quote
from uuid import NAMESPACE_URL, uuid5

import httpx2 as httpx
from pydantic import BaseModel, ValidationError
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.core.http import retry_seconds
from app.modules.players.pacing import RiotPacing
from app.modules.players.providers.normalize import normalize_acquisition
from app.modules.players.schemas import MatchAcquisition, Player, RankObservation, ResolvedPlayer

# Upstream HTTP logs may contain URLs with private player identifiers.
for logger_name in ("httpx", "httpx2", "httpcore", "httpcore2"):
    logging.getLogger(logger_name).setLevel(logging.WARNING)


class RiotAccount(BaseModel):
    puuid: str
    gameName: str | None = None
    tagLine: str | None = None


class RiotLeagueEntry(BaseModel):
    queueType: str
    tier: str | None = None
    rank: str | None = None
    leaguePoints: int | None = None


class RiotClient:
    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = monotonic,
        pacing: RiotPacing | None = None,
    ) -> None:
        self.settings = settings
        self.sleep = sleep
        self.clock = clock
        self.pacing = pacing
        self.lock = asyncio.Lock()
        self.next_request_at = 0.0
        self.blocked_until = 0.0
        self.http = httpx.AsyncClient(
            timeout=settings.riot_timeout_seconds,
            transport=transport,
            follow_redirects=False,
            trust_env=False,
        )

    async def close(self) -> None:
        await self.http.aclose()

    def observe_limits(self, response: httpx.Response) -> None:
        # Waiting a complete saturated window is conservative; never guess its reset time.
        for prefix in ("X-App-Rate-Limit", "X-Method-Rate-Limit"):
            try:
                limits = {
                    float(period): int(limit)
                    for limit, period in (
                        part.split(":")
                        for part in response.headers.get(prefix, "").split(",")
                        if part
                    )
                }
                counts = {
                    float(period): int(count)
                    for count, period in (
                        part.split(":")
                        for part in response.headers.get(f"{prefix}-Count", "").split(",")
                        if part
                    )
                }
                for period, limit in limits.items():
                    if math.isfinite(period) and period > 0 and counts.get(period, 0) >= limit:
                        self.blocked_until = max(self.blocked_until, self.clock() + period)
            except (ValueError, OverflowError):
                continue

    async def get(
        self,
        path: str,
        params: dict[str, int] | None = None,
        routing: Literal["regional", "platform"] = "regional",
        before_request: Callable[[], Awaitable[None]] | None = None,
    ) -> object:
        if not self.settings.enable_riot_integration:
            raise AppError(
                403, "riot_disabled", "A integração Riot está desativada neste ambiente."
            )
        key = self.settings.riot_api_key.get_secret_value().strip()
        if not key:
            raise AppError(
                503,
                "riot_key_missing",
                "Configure RIOT_API_KEY no .env do backend e reinicie a API.",
            )
        async with self.lock:
            for attempt in range(self.settings.riot_max_retries + 1):
                remaining = self.blocked_until - self.clock()
                if remaining > 0:
                    raise AppError(
                        429,
                        "riot_rate_limited",
                        "Aguarde antes de consultar a Riot novamente.",
                        math.ceil(remaining),
                    )
                await self.sleep(max(0, self.next_request_at - self.clock()))
                self.next_request_at = self.clock() + self.settings.riot_request_interval_seconds
                host = "br1" if routing == "platform" else "americas"
                scope = self.pacing.scope(key, host) if self.pacing is not None else ""
                if self.pacing is not None:
                    delay = await run_in_threadpool(
                        self.pacing.reserve, scope, self.settings.riot_request_interval_seconds
                    )
                    await self.sleep(delay)
                    await run_in_threadpool(self.pacing.ensure_open, scope)
                if before_request is not None:
                    await before_request()
                try:
                    host = "br1" if routing == "platform" else "americas"
                    response = await self.http.get(
                        f"https://{host}.api.riotgames.com{path}",
                        params=params,
                        headers={"X-Riot-Token": key},
                    )
                except httpx.RequestError:
                    if attempt == self.settings.riot_max_retries:
                        raise AppError(
                            504,
                            "riot_timeout",
                            "Não foi possível conectar à Riot. "
                            "Seus dados salvos continuam disponíveis.",
                        ) from None
                    await self.sleep(min(4, 0.5 * 2**attempt) + random.uniform(0, 0.25))
                    continue
                self.observe_limits(response)
                if self.pacing is not None:
                    await run_in_threadpool(
                        self.pacing.observe, scope, response.status_code, response.headers
                    )
                status = response.status_code
                if status == 200:
                    try:
                        return response.json()
                    except ValueError:
                        raise AppError(
                            502, "riot_invalid_response", "A Riot retornou uma resposta inválida."
                        ) from None
                if status in (401, 403):
                    raise AppError(
                        401,
                        "riot_key_rejected",
                        "A Riot recusou a chave. Ela pode ter expirado ou não ter permissão. "
                        "Atualize RIOT_API_KEY e reinicie a API.",
                    )
                if status == 404:
                    raise AppError(
                        404,
                        "riot_not_found",
                        "Conta ou partida não encontrada na Riot. Confira Nome#Tag e região.",
                    )
                if status == 429:
                    wait = retry_seconds(response.headers.get("Retry-After"))
                    self.blocked_until = max(self.blocked_until, self.clock() + wait)
                    raise AppError(
                        429,
                        "riot_rate_limited",
                        "Limite da Riot atingido. Seus dados salvos continuam disponíveis.",
                        wait,
                    )
                if status >= 500:
                    if "Retry-After" in response.headers:
                        wait = retry_seconds(response.headers["Retry-After"])
                        self.blocked_until = max(self.blocked_until, self.clock() + wait)
                        raise AppError(
                            503,
                            "riot_unavailable",
                            "A Riot está temporariamente indisponível.",
                            wait,
                        )
                    if attempt < self.settings.riot_max_retries:
                        await self.sleep(min(4, 0.5 * 2**attempt) + random.uniform(0, 0.25))
                        continue
                    raise AppError(
                        503,
                        "riot_unavailable",
                        "A Riot está temporariamente indisponível. Tente novamente mais tarde.",
                    )
                raise AppError(
                    502,
                    "riot_request_failed",
                    "A Riot não aceitou a consulta. "
                    "Dados de demonstração não serão usados como dados reais.",
                )
        raise AppError(503, "riot_unavailable", "Serviço indisponível.")


class RiotMatchProvider:
    def __init__(self, client: RiotClient) -> None:
        self.client = client

    async def get_rank(self, puuid: str) -> RankObservation | None:
        try:
            payload = await self.client.get(
                f"/tft/league/v1/by-puuid/{quote(puuid, safe='')}",
                routing="platform",
            )
            if not isinstance(payload, list):
                return None
            tiers = {
                "IRON": "Ferro",
                "BRONZE": "Bronze",
                "SILVER": "Prata",
                "GOLD": "Ouro",
                "PLATINUM": "Platina",
                "EMERALD": "Esmeralda",
                "DIAMOND": "Diamante",
                "MASTER": "Mestre",
                "GRANDMASTER": "Grão-Mestre",
                "CHALLENGER": "Desafiante",
            }
            for item in payload:
                entry = RiotLeagueEntry.model_validate(item)
                if (
                    entry.queueType == "RANKED_TFT"
                    and entry.tier
                    and entry.rank
                    and entry.leaguePoints is not None
                ):
                    tier = tiers.get(entry.tier, entry.tier)
                    return RankObservation(
                        observed_at=datetime.now(UTC),
                        label=f"{tier} {entry.rank} · {entry.leaguePoints} PDL",
                        tier=entry.tier,
                        division=entry.rank,
                        league_points=entry.leaguePoints,
                    )
        except (AppError, ValidationError):
            # Ranking is optional; failed lookups must never produce an invented rank.
            return None
        return None

    async def get_player(self, game_name: str, tag_line: str, region: str) -> ResolvedPlayer:
        if region != "BR1":
            raise AppError(
                422, "unsupported_region", "Apenas Brasil (BR1) está disponível nesta fase."
            )
        payload = await self.client.get(
            "/riot/account/v1/accounts/by-riot-id/"
            f"{quote(game_name, safe='')}/{quote(tag_line, safe='')}"
        )
        try:
            raw = RiotAccount.model_validate(payload)
            if not raw.puuid or len(raw.puuid) > 200:
                raise ValueError("Invalid PUUID")
        except (ValidationError, ValueError):
            raise AppError(
                502, "riot_invalid_response", "A Riot retornou um perfil inválido."
            ) from None
        player_id = str(uuid5(NAMESPACE_URL, f"alotactics:riot:{region}:{raw.puuid}"))
        rank = await self.get_rank(raw.puuid)
        return ResolvedPlayer(
            profile=Player(
                id=player_id,
                game_name=raw.gameName or game_name,
                tag_line=raw.tagLine or tag_line,
                region="BR1",
                source="riot",
                rank=rank.label if rank else None,
            ),
            puuid=raw.puuid,
            rank_observation=rank,
        )

    async def get_matches(self, puuid: str, limit: int) -> list[str]:
        payload = await self.client.get(
            f"/tft/match/v1/matches/by-puuid/{quote(puuid, safe='')}/ids",
            {"start": 0, "count": limit},
        )
        if not isinstance(payload, list) or any(
            not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", item)
            for item in payload
        ):
            raise AppError(502, "riot_invalid_response", "A Riot retornou um histórico inválido.")
        return list(dict.fromkeys(str(item) for item in payload))[:limit]

    async def get_match_details(self, match_id: str, puuid: str) -> MatchAcquisition:
        payload = await self.client.get(f"/tft/match/v1/matches/{quote(match_id, safe='')}")
        return normalize_acquisition(payload, puuid, match_id)
