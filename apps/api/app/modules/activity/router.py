from typing import Literal

from fastapi import APIRouter, Query, Request

from app.api.access import guard_ai_local
from app.core.requests import session_hash
from app.modules.activity.repository import LabRepository
from app.modules.activity.schemas import LabState

router = APIRouter(prefix="/api/lab", tags=["internal-lab"])


@router.get("", response_model=LabState)
def state(
    request: Request,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
    kind: Literal["generation", "embedding"] | None = None,
    status: Literal["success", "failed", "running"] | None = None,
) -> LabState:
    guard_ai_local(request)
    repository: LabRepository = request.app.state.lab_repository
    return repository.state(
        request.app.state.settings, session_hash(request), limit, offset, kind, status
    )
