"""One exclusive local worker. Durable requests are explicit; interruption never replays work."""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from time import perf_counter
from typing import Literal
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from app.core.errors import AppError
from app.core.observability import emit_event
from app.modules.meta.jobs import MetaJob, RebuildJobRequest
from app.modules.meta.service import MetaService


class MetaWorker:
    def __init__(self, service: MetaService):
        self.service = service
        self.jobs = service.jobs
        self.owner = str(uuid4())

    async def run_once(self) -> bool:
        claimed = await run_in_threadpool(self.jobs.claim, self.owner)
        if claimed is None:
            return False
        job, request = claimed
        started = perf_counter()
        emit_event("meta_job_claimed", job_id=job.id, kind=job.kind)

        def fence() -> None:
            self.jobs.fence(job.id, self.owner)

        self.service.fence = fence
        task = asyncio.create_task(self.execute(job, request))
        try:
            while not task.done():
                done, _ = await asyncio.wait({task}, timeout=1)
                if not done:
                    await run_in_threadpool(self.jobs.heartbeat, job.id, self.owner)
            result, code = await task
            status: Literal["paused", "complete"] = "paused" if code else "complete"
            await run_in_threadpool(self.jobs.finish, job.id, self.owner, status, result, code)
        except asyncio.CancelledError:
            # Cooperative fences stop CPU/publication work; do not abandon a writing thread.
            await run_in_threadpool(self.jobs.cancel, job.id)
            await asyncio.shield(task)
            await run_in_threadpool(
                self.jobs.finish, job.id, self.owner, "paused", None, "meta_worker_interrupted"
            )
            raise
        except Exception as error:
            code = error.code if isinstance(error, AppError) else "meta_worker_failed"
            # Never free the active slot while an owned task could still publish.
            await run_in_threadpool(self.jobs.cancel, job.id)
            if not task.done():
                await task
            await run_in_threadpool(self.jobs.finish, job.id, self.owner, "failed", None, code)
        finally:
            finished = await run_in_threadpool(self.jobs.get, job.id)
            emit_event(
                "meta_job_finished",
                job_id=job.id,
                kind=job.kind,
                status=finished.status,
                error_code=finished.error_code,
                duration_ms=round((perf_counter() - started) * 1000),
            )
            self.service.fence = None
        return True

    async def execute(
        self, job: MetaJob, request: dict[str, object]
    ) -> tuple[dict[str, object] | None, str | None]:
        try:
            if self.service.fence:
                await run_in_threadpool(self.service.fence)
            if job.kind == "rebuild":
                query = RebuildJobRequest.model_validate(request)
                result = await self.service.rebuild(query.set_number, query.patch)
                return result.model_dump(mode="json"), None
            if not job.run_id:
                raise AppError(409, "meta_job_invalid", "Coleta sem execução associada.")
            state, checkpoint = await run_in_threadpool(
                self.service.repository.load_run, job.run_id
            )
            self.service.require_private_collection()
            self.service.require_capacity(state.request)
            if datetime.now(UTC).timestamp() - int(checkpoint["end_time"]) > 14 * 86400:
                raise AppError(409, "meta_expired_run", "A janela da coleta em fila expirou.")
            if state.retry_at and state.retry_at > datetime.now(UTC):
                raise AppError(429, "meta_cooldown", "A coleta ainda está em intervalo de espera.")
            state.status = "running"
            await run_in_threadpool(self.service.repository.save_run, state, checkpoint)
            await self.service.run(job.run_id)
            state, _ = await run_in_threadpool(self.service.repository.load_run, job.run_id)
            return state.model_dump(mode="json"), state.error_code
        except Exception as error:
            code = error.code if isinstance(error, AppError) else "meta_worker_failed"
            if job.run_id:
                state, checkpoint = await run_in_threadpool(
                    self.service.repository.load_run, job.run_id
                )
                state.status, state.error_code = "paused", code
                await run_in_threadpool(self.service.repository.save_run, state, checkpoint)
            return None, code

    async def serve(self, stop: Callable[[], bool] = lambda: False) -> None:
        while not stop():
            if not await self.run_once():
                await asyncio.sleep(1)
