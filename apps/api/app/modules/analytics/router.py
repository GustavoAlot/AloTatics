from fastapi import APIRouter, Query, Request

from app.api.access import guard_private
from app.core.errors import AppError
from app.modules.analytics.schemas import Dashboard
from app.modules.analytics.service import build_dashboard
from app.modules.players.repository import MatchRepository

router = APIRouter(prefix="/api", tags=["players"])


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
