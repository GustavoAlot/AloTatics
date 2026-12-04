from fastapi import APIRouter, Request

from app.api.access import guard_ai_local
from app.modules.knowledge.schemas import KnowledgeSearch, KnowledgeState, SearchResult
from app.modules.knowledge.service import KnowledgeService

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("", response_model=KnowledgeState)
def state(request: Request) -> KnowledgeState:
    service: KnowledgeService = request.app.state.knowledge_service
    result = service.state()
    if request.app.state.settings.app_env == "production":
        result.latest_execution = None
    return result


@router.post("/index", response_model=KnowledgeState)
async def index(request: Request) -> KnowledgeState:
    guard_ai_local(request)
    service: KnowledgeService = request.app.state.knowledge_service
    return await service.index()


@router.post("/search", response_model=SearchResult)
async def search(request: Request, query: KnowledgeSearch) -> SearchResult:
    guard_ai_local(request)
    service: KnowledgeService = request.app.state.knowledge_service
    return await service.search(query)
