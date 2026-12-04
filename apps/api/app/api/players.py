import asyncio
from typing import Literal

from fastapi import APIRouter, Query, Request

from app.core.config import Settings
from app.core.errors import AppError
from app.integrations.demo import DemoMatchProvider
from app.repositories.matches import MatchRepository
from app.schemas.tft import Dashboard, Match, Player, SyncRequest, SyncResult
from app.services.diagnosis import ai_capability
from app.services.performance import build_dashboard
from app.services.sync import SyncService

router = APIRouter(prefix="/api", tags=["players"])


def guard_private(request: Request) -> None:
    settings: Settings = request.app.state.settings
    if (
        not settings.enable_riot_integration
        or settings.app_env == "production"
        or request.client is None
        or request.client.host not in {"127.0.0.1", "::1"}
        or request.url.hostname not in {"127.0.0.1", "localhost", "::1"}
    ):
        raise AppError(
            403,
            "riot_private_only",
            "Dados Riot estão disponíveis apenas no ambiente privado local habilitado.",
        )


@router.get("/config")
def public_configuration(request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    demo: DemoMatchProvider = request.app.state.demo_provider
    return {
        "phase": 5,
        "mode": "public_demo" if settings.app_env == "production" else "local",
        "data_provider": settings.data_provider,
        "riot_enabled": settings.enable_riot_integration
        and bool(settings.riot_api_key.get_secret_value().strip()),
        "default_region": settings.riot_default_platform,
        "max_matches_per_sync": settings.max_matches_per_sync,
        "demo_players": [player.model_dump() for player in demo.players],
        "ai": ai_capability(settings).model_dump(),
        "coach": {
            "max_model_calls": settings.coach_max_model_calls,
            "max_tool_calls": settings.coach_max_tool_calls,
            "max_history_turns": settings.coach_max_history_turns,
            "max_turns": settings.coach_max_turns,
        },
    }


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


@router.get("/players/{player_id}/dashboard", response_model=Dashboard)
def dashboard(
    request: Request,
    player_id: str,
    limit: int = Query(default=20, ge=10, le=50),
    patch: str | None = Query(default=None, max_length=100),
    set_number: int | None = Query(default=None, ge=1),
    queue_id: int = 1100,
) -> Dashboard:
    if limit not in {10, 20, 50} or queue_id not in {1090, 1100}:
        raise AppError(
            422, "invalid_filter", "Selecione 10, 20 ou 50 partidas e uma fila suportada."
        )
    repository: MatchRepository = request.app.state.repository
    player, matches, synced_at, _ = repository.load(player_id)
    if player.source == "riot":
        guard_private(request)
    return build_dashboard(player, matches, synced_at, limit, patch, set_number, queue_id)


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
