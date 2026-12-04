from fastapi import Request

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.players.repository import MatchRepository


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


def authorize_player(request: Request, player_id: str) -> None:
    repository: MatchRepository = request.app.state.repository
    profile, _, _, _ = repository.load(player_id)
    if profile.source == "riot":
        guard_private(request)


def guard_ai_local(request: Request) -> None:
    settings: Settings = request.app.state.settings
    origin = request.headers.get("origin")
    if origin and origin not in settings.cors_origins:
        raise AppError(403, "origin_not_allowed", "Origem não autorizada.")
    if (
        settings.app_env == "production"
        or request.client is None
        or request.client.host not in {"127.0.0.1", "::1"}
        or request.url.hostname not in {"localhost", "127.0.0.1", "::1"}
    ):
        raise AppError(
            403, "ai_private_only", "A geração de IA está restrita ao ambiente local nesta fase."
        )
