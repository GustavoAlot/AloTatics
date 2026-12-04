from fastapi import APIRouter, Request

from app.core.config import Settings
from app.modules.generation.capability import ai_capability
from app.modules.players.providers.demo import DemoMatchProvider

router = APIRouter(prefix="/api", tags=["players"])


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
