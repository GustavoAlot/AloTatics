"""Application factory: isolated configuration, explicit CORS, safe HTTP errors."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from time import perf_counter
from uuid import uuid4

import httpx2 as httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app import __version__
from app.api.configuration import router as configuration_router
from app.api.health import router as health_router
from app.api.provider_check import router as provider_check_router
from app.core.config import Settings
from app.core.errors import AppError
from app.core.observability import (
    RequestTrace,
    configure_logging,
    emit_event,
    release_logging,
    trace_context,
)
from app.core.requests import RequestSizeMiddleware
from app.core.runtime import RuntimeLease
from app.infrastructure.database import Database, migrate
from app.infrastructure.gemini import GeminiProvider
from app.modules.activity.provider_check import ProviderCheck
from app.modules.activity.repository import LabRepository
from app.modules.activity.router import router as lab_router
from app.modules.analytics.router import router as analytics_router
from app.modules.coach.repository import ConversationRepository
from app.modules.coach.router import router as coach_router
from app.modules.coach.service import CoachService
from app.modules.demo.router import router as demo_router
from app.modules.demo.service import assert_public_database
from app.modules.diagnostics.repository import AnalysisRepository
from app.modules.diagnostics.router import router as diagnosis_router
from app.modules.diagnostics.service import DiagnosisService
from app.modules.generation.ports import (
    CoachGenerationProvider,
    ConnectivityProvider,
    StructuredGenerationProvider,
)
from app.modules.generation.repository import ExecutionRepository
from app.modules.knowledge.ports import EmbeddingProvider
from app.modules.knowledge.providers.gemini import GeminiEmbeddingProvider
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.router import router as knowledge_router
from app.modules.knowledge.service import KnowledgeService
from app.modules.meta.ports import MetaDataProvider
from app.modules.meta.providers.riot import RiotMetaProvider
from app.modules.meta.repository import MetaRepository
from app.modules.meta.router import router as meta_router
from app.modules.meta.service import MetaService
from app.modules.players.observations import ObservationRepository
from app.modules.players.pacing import RiotPacing
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.providers.riot import RiotClient, RiotMatchProvider
from app.modules.players.repository import MatchRepository
from app.modules.players.router import router as players_router
from app.modules.players.service import SyncService


def error_response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )


def create_app(
    settings: Settings | None = None,
    riot_transport: httpx.AsyncBaseTransport | None = None,
    ai_provider: StructuredGenerationProvider | None = None,
    coach_provider: CoachGenerationProvider | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    connectivity_provider: ConnectivityProvider | None = None,
    meta_provider: MetaDataProvider | None = None,
) -> FastAPI:
    config = settings if settings is not None else Settings()
    database = Database(config.resolved_database_url)
    repository = MatchRepository(database)
    demo_provider = DemoMatchProvider()
    riot_client = RiotClient(config, transport=riot_transport, pacing=RiotPacing(database))
    meta = MetaService(
        MetaRepository(database),
        meta_provider if meta_provider is not None else RiotMetaProvider(riot_client),
        config,
    )
    generation_provider = ai_provider if ai_provider is not None else GeminiProvider(config)
    coaching_provider = coach_provider if coach_provider is not None else GeminiProvider(config)
    probe_provider: ConnectivityProvider
    if connectivity_provider is not None:
        probe_provider = connectivity_provider
    elif isinstance(generation_provider, GeminiProvider):
        probe_provider = generation_provider
    else:
        probe_provider = GeminiProvider(config)
    inference_lock = asyncio.Lock()
    analyses = AnalysisRepository(database)
    executions = ExecutionRepository(database)
    conversations = ConversationRepository(database)
    embedding_client = (
        embedding_provider if embedding_provider is not None else GeminiEmbeddingProvider(config)
    )
    knowledge = KnowledgeService(KnowledgeRepository(database), embedding_client, config)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        lease = RuntimeLease(database.engine)
        async with AsyncExitStack() as cleanup:
            log_handler = configure_logging(config)
            cleanup.callback(release_logging, log_handler)
            cleanup.callback(database.close)
            cleanup.push_async_callback(run_in_threadpool, lease.close)
            providers = (
                riot_client,
                generation_provider,
                coaching_provider,
                embedding_client,
                probe_provider,
            )
            for provider in {id(item): item for item in providers}.values():
                cleanup.push_async_callback(provider.close)
            cleanup.push_async_callback(meta.close)
            await run_in_threadpool(lease.acquire)
            if config.app_env != "production":
                await run_in_threadpool(migrate, database.engine)
                await run_in_threadpool(ObservationRepository(database).prune)
                await run_in_threadpool(executions.recover_interrupted)
                await run_in_threadpool(knowledge.repository.recover_interrupted)
                await run_in_threadpool(conversations.recover_interrupted)
                if config.meta_execution_mode == "embedded":
                    await run_in_threadpool(meta.repository.recover)
                await run_in_threadpool(meta.repository.prune)
            else:
                await run_in_threadpool(
                    assert_public_database, database, frozenset(p.id for p in demo_provider.players)
                )
            yield

    application = FastAPI(
        title=f"{config.app_name} API",
        description="Post-game TFT learning platform. Phase 5: execution Lab and demo preparation.",
        version=__version__,
        lifespan=lifespan,
    )
    application.state.settings = config
    application.state.database = database
    application.state.repository = repository
    application.state.demo_provider = demo_provider
    application.state.riot_client = riot_client
    application.state.meta_service = meta
    application.state.diagnosis_service = DiagnosisService(
        repository,
        analyses,
        executions,
        generation_provider,
        config,
        inference_lock,
        knowledge,
        meta,
    )
    application.state.coach_service = CoachService(
        repository,
        conversations,
        executions,
        coaching_provider,
        config,
        inference_lock,
        knowledge,
        meta,
    )
    application.state.knowledge_service = knowledge
    application.state.lab_repository = LabRepository(database)
    application.state.provider_check = ProviderCheck(
        repository,
        executions,
        probe_provider,
        config,
        inference_lock,
        demo_provider.players[0].id,
        application.state.diagnosis_service,
    )
    application.state.sync_service = SyncService(
        repository, {"demo": demo_provider, "riot": RiotMatchProvider(riot_client)}, config
    )
    application.include_router(meta_router)

    @application.middleware("http")
    async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Generate our own ID rather than logging an arbitrary caller-supplied value.
        request.state.request_id = str(uuid4())
        trace = RequestTrace(request.state.request_id)
        token = trace_context.set(trace)
        started = perf_counter()
        try:
            response = await call_next(request)
        except Exception as error:
            # Do not log exceptions, inputs, headers or configuration that may contain secrets.
            emit_event("request_failed", level=logging.ERROR, error_type=type(error).__name__)
            response = error_response(request, 500, "internal_error", "Erro interno do servidor.")
            trace.error_code = "internal_error"
        except BaseException:
            emit_event("request_interrupted", level=logging.WARNING)
            trace_context.reset(token)
            raise
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        route = getattr(request.scope.get("route"), "path", "unmatched")
        emit_event(
            "request_completed",
            route=route,
            method=request.method,
            status=response.status_code,
            error_code=trace.error_code,
            duration_ms=round((perf_counter() - started) * 1000, 2),
        )
        trace_context.reset(token)
        return response

    @application.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        trace = trace_context.get()
        if trace is not None:
            trace.error_code = "http_error"
        return error_response(request, exc.status_code, "http_error", "Recurso indisponível.")

    @application.exception_handler(AppError)
    async def handle_application_error(request: Request, exc: AppError) -> JSONResponse:
        trace = trace_context.get()
        if trace is not None:
            trace.error_code = exc.code
        response = error_response(request, exc.status, exc.code, exc.message)
        if exc.retry_after is not None:
            response.headers["Retry-After"] = str(exc.retry_after)
        return response

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        trace = trace_context.get()
        if trace is not None:
            trace.error_code = "validation_error"
        return error_response(request, 422, "validation_error", "Verifique os dados enviados.")

    application.include_router(health_router)
    application.include_router(provider_check_router)
    application.include_router(configuration_router)
    application.include_router(analytics_router)
    application.include_router(players_router)
    application.include_router(diagnosis_router)
    application.include_router(coach_router)
    application.include_router(knowledge_router)
    application.include_router(lab_router)
    application.include_router(demo_router)
    application.add_middleware(RequestSizeMiddleware, max_bytes=config.max_request_body_bytes)
    # Added last so CORS also wraps the safe error responses from request_context.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Session-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
        allow_credentials=False,
    )
    return application


# Backwards-compatible factory alias. Importing this module must not load local secrets.
# New commands use app.main:create_app with uvicorn --factory.
app = create_app
