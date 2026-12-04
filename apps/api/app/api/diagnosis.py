from fastapi import APIRouter, Query, Request

from app.api.players import guard_private
from app.core.config import Settings
from app.core.errors import AppError
from app.core.requests import session_hash
from app.repositories.matches import MatchRepository
from app.schemas.diagnosis import DiagnosisQuery, DiagnosisState
from app.services.diagnosis import DiagnosisService

router = APIRouter(prefix="/api/players", tags=["diagnosis"])


def authorize_player(request: Request, player_id: str) -> None:
    repository: MatchRepository = request.app.state.repository
    profile, _, _, _ = repository.load(player_id)
    if profile.source == "riot":
        guard_private(request)


@router.get("/{player_id}/diagnosis", response_model=DiagnosisState)
def diagnosis_state(
    request: Request,
    player_id: str,
    limit: int = Query(default=20, ge=10, le=50),
    patch: str | None = Query(default=None, max_length=100),
    set_number: int | None = Query(default=None, ge=1),
    queue_id: int = 1100,
) -> DiagnosisState:
    authorize_player(request, player_id)
    if limit not in {10, 20, 50} or queue_id not in {1090, 1100}:
        raise AppError(422, "invalid_filter", "Selecione uma quantidade e fila suportadas.")
    service: DiagnosisService = request.app.state.diagnosis_service
    return service.state(
        player_id,
        DiagnosisQuery.model_validate(
            {
                "limit": limit,
                "patch": patch,
                "set_number": set_number,
                "queue_id": queue_id,
            }
        ),
    )


@router.post("/{player_id}/diagnosis", response_model=DiagnosisState)
async def generate_diagnosis(
    request: Request, player_id: str, query: DiagnosisQuery
) -> DiagnosisState:
    guard_ai_local(request)
    # Resolve and guard real-data access before entering the async generation service.
    from starlette.concurrency import run_in_threadpool

    await run_in_threadpool(authorize_player, request, player_id)
    service: DiagnosisService = request.app.state.diagnosis_service
    return await service.generate(player_id, query, session_hash=session_hash(request))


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
