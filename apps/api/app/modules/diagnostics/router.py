from fastapi import APIRouter, Query, Request

from app.api.access import authorize_player, guard_ai_local
from app.core.errors import AppError
from app.core.requests import session_hash
from app.modules.diagnostics.schemas import DiagnosisQuery, DiagnosisState
from app.modules.diagnostics.service import DiagnosisService

router = APIRouter(prefix="/api/players", tags=["diagnosis"])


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
