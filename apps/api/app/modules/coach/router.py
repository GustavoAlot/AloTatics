from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from app.api.access import authorize_player, guard_ai_local
from app.core.requests import session_hash
from app.modules.coach.schemas import (
    CoachMessage,
    CoachTurn,
    Conversation,
    ConversationCreate,
    ConversationDetail,
)
from app.modules.coach.service import CoachService

router = APIRouter(prefix="/api/players/{player_id}/conversations", tags=["coach"])


def authorize(request: Request, player_id: str) -> CoachService:
    # Even demo conversations may contain the owner's private free text.
    guard_ai_local(request)
    authorize_player(request, player_id)
    service: CoachService = request.app.state.coach_service
    return service


@router.get("", response_model=list[Conversation])
def conversations(request: Request, player_id: str) -> list[Conversation]:
    return authorize(request, player_id).conversations.list(player_id)


@router.post("", response_model=Conversation)
def create_conversation(
    request: Request,
    player_id: str,
    query: ConversationCreate,
) -> Conversation:
    return authorize(request, player_id).create(player_id, query)


@router.get("/{conversation_id}", response_model=ConversationDetail)
def conversation(request: Request, player_id: str, conversation_id: str) -> ConversationDetail:
    return authorize(request, player_id).conversations.detail(player_id, conversation_id)


@router.post("/{conversation_id}/messages", response_model=CoachTurn)
async def send_message(
    request: Request,
    player_id: str,
    conversation_id: str,
    message: CoachMessage,
) -> CoachTurn:
    service = await run_in_threadpool(authorize, request, player_id)
    return await service.send(
        player_id, conversation_id, message, session_hash=session_hash(request)
    )
