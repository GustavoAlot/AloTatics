import asyncio
from typing import Literal

from fastapi import APIRouter, Request

from app.api.access import guard_ai_local, guard_private
from app.core.config import Settings
from app.core.errors import AppError
from app.modules.players.observations import ObservationRepository
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import Match, Player, RankObservation, SyncRequest, SyncResult
from app.modules.players.service import SyncService

router = APIRouter(prefix="/api", tags=["players"])


@router.get("/players/{player_id}/rank-history", response_model=list[RankObservation])
def rank_history(request: Request, player_id: str) -> list[RankObservation]:
    guard_ai_local(request)
    repository: MatchRepository = request.app.state.repository
    player, _, _, _ = repository.load(player_id)
    if player.source == "riot":
        guard_private(request)
    return ObservationRepository(repository.database).ranks(player_id)


@router.post("/players/sync", response_model=SyncResult)
async def sync_player(request: Request, query: SyncRequest) -> SyncResult:
    settings: Settings = request.app.state.settings
    origin = request.headers.get("origin")
    if origin and origin not in settings.cors_origins:
        raise AppError(403, "origin_not_allowed", "Origem não autorizada.")
    if query.provider == "riot":
        guard_private(request)
    if settings.app_env == "production":
        # Fixed fixture lookup only; no writes, external calls or caller-defined profiles.
        demo: DemoMatchProvider = request.app.state.demo_provider
        resolved = await demo.get_player(query.game_name, query.tag_line, query.region)
        repository: MatchRepository = request.app.state.repository
        player, matches, synced_at, _ = repository.load(resolved.profile.id)
        return SyncResult(
            player=player,
            new_matches=0,
            total_matches=len(matches),
            cached=True,
            synced_at=synced_at,
        )
    service: SyncService = request.app.state.sync_service
    try:
        async with asyncio.timeout(180):
            return await service.sync(query)
    except TimeoutError:
        raise AppError(
            504,
            "sync_timeout",
            "A sincronização demorou demais. Seus dados salvos foram preservados.",
        ) from None


@router.get("/players", response_model=list[Player])
def list_players(request: Request, source: Literal["demo", "riot"] = "demo") -> list[Player]:
    if source == "riot":
        guard_private(request)
    repository: MatchRepository = request.app.state.repository
    return repository.players(source)


@router.get("/players/{player_id}/matches/{match_id}", response_model=Match)
def match_details(request: Request, player_id: str, match_id: str) -> Match:
    repository: MatchRepository = request.app.state.repository
    player, matches, _, _ = repository.load(player_id)
    if player.source == "riot":
        guard_private(request)
    for match in matches:
        if match.id == match_id:
            return match
    raise AppError(404, "match_not_found", "Partida não encontrada no histórico deste jogador.")
