from fastapi import APIRouter, Query, Request
from starlette.concurrency import run_in_threadpool

from app.api.access import guard_ai_local, guard_private
from app.core.errors import AppError
from app.modules.meta.jobs import MetaJob, RebuildJobRequest
from app.modules.meta.schemas import (
    CollectionRequest,
    CollectionState,
    MetaQuery,
    MetaReport,
    RebuildResult,
)
from app.modules.meta.service import MetaService

router = APIRouter(prefix="/api/internal/meta", tags=["private-meta-reference"])


def service(request: Request) -> MetaService:
    guard_ai_local(request)
    guard_private(request)
    result: MetaService = request.app.state.meta_service
    return result


@router.get("/collection", response_model=CollectionState | None)
async def collection(request: Request) -> CollectionState | None:
    return await run_in_threadpool(service(request).repository.latest_run)


@router.post("/collection", response_model=CollectionState, status_code=202)
async def start(request: Request, body: CollectionRequest) -> CollectionState:
    return await service(request).start(body)


@router.post("/collection/{run_id}/resume", response_model=CollectionState, status_code=202)
async def resume(request: Request, run_id: str) -> CollectionState:
    return await service(request).resume(run_id)


@router.get("/collection/{run_id}", response_model=CollectionState)
async def collection_run(request: Request, run_id: str) -> CollectionState:
    return (await run_in_threadpool(service(request).repository.load_run, run_id))[0]


@router.post("/query", response_model=MetaReport)
async def query(
    request: Request, body: MetaQuery, set_number: int, patch: str | None = None
) -> MetaReport:
    return await run_in_threadpool(service(request).report, set_number, patch, body)


@router.post("/collection/{run_id}/pause", response_model=CollectionState)
async def pause(request: Request, run_id: str) -> CollectionState:
    return await service(request).pause(run_id)


@router.post("/rebuild", response_model=RebuildResult)
async def rebuild(
    request: Request,
    set_number: int = Query(ge=1, le=100),
    patch: str | None = Query(default=None, pattern=r"^\d+\.\d+$", max_length=12),
) -> RebuildResult:
    current = service(request)
    if current.settings.meta_execution_mode == "worker":
        raise AppError(409, "meta_worker_required", "Envie o reprocessamento para /jobs/rebuild.")
    return await current.rebuild(set_number, patch)


@router.get("/capacity")
async def capacity(request: Request) -> dict[str, object]:
    settings = service(request).settings
    return {
        "execution_mode": settings.meta_execution_mode,
        "max_games": settings.meta_max_games_per_run,
        "max_requests": settings.meta_max_requests_per_run,
        "max_seeds": settings.meta_max_seeds,
        "source_capacity": settings.meta_source_capacity,
        "max_history_pages": settings.meta_max_history_pages,
        "source_batch_size": settings.meta_source_batch_size,
        "max_group_rows": settings.meta_max_group_rows,
        "compute_seconds": settings.meta_compute_seconds,
    }


@router.get("/jobs", response_model=list[MetaJob])
async def jobs(request: Request) -> list[MetaJob]:
    return await run_in_threadpool(service(request).jobs.recent)


@router.post("/jobs/rebuild", response_model=MetaJob, status_code=202)
async def queue_rebuild(request: Request, body: RebuildJobRequest) -> MetaJob:
    current = service(request)
    if current.settings.meta_execution_mode != "worker":
        raise AppError(409, "meta_worker_disabled", "Configure o worker antes de enviar trabalhos.")
    return await run_in_threadpool(current.jobs.enqueue, "rebuild", body.model_dump(mode="json"))


@router.get("/jobs/{job_id}", response_model=MetaJob)
async def job(request: Request, job_id: str) -> MetaJob:
    return await run_in_threadpool(service(request).jobs.get, job_id)


@router.post("/jobs/{job_id}/pause", response_model=MetaJob)
async def pause_job(request: Request, job_id: str) -> MetaJob:
    return await run_in_threadpool(service(request).jobs.cancel, job_id)
