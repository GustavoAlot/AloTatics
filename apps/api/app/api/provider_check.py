"""Explicit operational checks; the Lab remains metadata-only."""

from fastapi import APIRouter, Request

from app.api.access import guard_ai_local
from app.core.requests import session_hash
from app.core.schemas import StrictModel
from app.modules.activity.provider_check import ProviderCheck
from app.modules.generation.ports import ProbeMode
from app.modules.generation.schemas import AIExecution

router = APIRouter(prefix="/api/internal", tags=["internal-provider-check"])


class ProviderCheckRequest(StrictModel):
    mode: ProbeMode = "plain"


@router.post("/provider-check", response_model=AIExecution)
async def provider_check(request: Request, body: ProviderCheckRequest) -> AIExecution:
    guard_ai_local(request)
    service: ProviderCheck = request.app.state.provider_check
    return await service.run(session_hash(request), body.mode)
