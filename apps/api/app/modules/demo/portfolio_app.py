"""Stateless read-only portfolio: no provider clients, private DB or write routes."""

import hashlib
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app import __version__
from app.core.config import Settings
from app.core.errors import AppError
from app.infrastructure.database import Database
from app.modules.analytics.schemas import Dashboard
from app.modules.analytics.service import build_dashboard
from app.modules.demo.portfolio_schemas import (
    PortfolioArchive,
    PublishedConversation,
    PublishedInsight,
)
from app.modules.meta.models import MetaGroupRow, MetaSnapshotRow
from app.modules.meta.queries import MetaQueries
from app.modules.meta.schemas import MetaQuery, MetaReferenceNotice, MetaReport
from app.modules.players.schemas import Match, Player


def load_portfolio(directory: Path) -> tuple[PortfolioArchive, Database]:
    directory = directory.resolve(strict=True)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    expected = {"portfolio.json", "reference.sqlite"}
    if set(manifest.get("files", {})) != expected:
        raise ValueError("Incomplete portfolio manifest")
    for name in expected:
        with (directory / name).open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != manifest["files"][name]:
            raise ValueError("Portfolio checksum mismatch; export a new reviewed snapshot")
    archive = PortfolioArchive.model_validate_json(
        (directory / "portfolio.json").read_text(encoding="utf-8")
    )
    database = Database(
        f"sqlite+pysqlite:///{(directory / 'reference.sqlite').as_posix()}",
        read_only=True,
        immutable=True,
    )
    try:
        with database.sessions() as session:
            tables = set(session.scalars(text("SELECT name FROM sqlite_master WHERE type='table'")))
            if tables != {"meta_snapshots", "meta_stat_groups"}:
                raise ValueError("Portfolio reference must contain only published aggregates")
            snapshots = session.scalars(select(MetaSnapshotRow)).all()
            if (
                len(snapshots) != 1
                or snapshots[0].id != archive.reference.snapshot_id
                or snapshots[0].state != "published"
                or snapshots[0].lineage != {}
                or snapshots[0].payload != archive.reference.model_dump(mode="json")
            ):
                raise ValueError("Portfolio reference scope mismatch")
            count = session.scalar(select(func.count()).select_from(MetaGroupRow))
            if count != manifest.get("group_rows"):
                raise ValueError("Portfolio aggregate count mismatch")
        return archive, database
    except BaseException:
        database.close()
        raise


def create_portfolio_app(directory: Path, origins: list[str]) -> FastAPI:
    """Explicit factory, independent of dotenv and all live/private application routes."""
    Settings.validate_origins(origins)
    archive, database = load_portfolio(directory)
    reference = archive.reference.model_copy(deep=True)
    reference.stale = (datetime.now(UTC) - reference.computed_at).total_seconds() > 21600 or (
        datetime.now(UTC) - reference.newest_game_at
    ).total_seconds() > 86400

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            database.close()

    app = FastAPI(title="AloTactics portfolio API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET"],
        allow_headers=["Content-Type", "X-Session-ID"],
    )

    @app.middleware("http")
    async def public_headers(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(uuid4())
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "public, max-age=60"
        return response

    @app.exception_handler(AppError)
    async def application_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_query(_: Request, __: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "invalid_filter", "message": "Verifique os filtros."}},
        )

    def player_scope(player_id: str) -> None:
        if player_id != archive.player.id:
            raise AppError(404, "player_not_found", "Perfil não disponível nesta demonstração.")

    @app.get("/health/ready")
    def health() -> dict[str, str]:
        with database.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "schema": "portfolio-v1"}

    @app.get("/health")
    def liveness() -> dict[str, object]:
        return {
            "status": "ok",
            "service": "alotactics-api",
            "version": __version__,
            "environment": "production",
            "data_provider": "riot",
            "phase": 5,
        }

    @app.get("/api/config")
    def configuration() -> dict[str, object]:
        return {
            "phase": 5,
            "mode": "public_demo",
            "data_provider": "riot",
            "riot_enabled": False,
            "default_region": "BR1",
            "max_matches_per_sync": 50,
            "demo_players": [],
            "published_players": [archive.player.model_dump(mode="json")],
            "portfolio": {
                "exported_at": archive.exported_at.isoformat(),
                "history_count": len(archive.matches),
                "reference": MetaReferenceNotice.from_sample(reference).model_dump(mode="json"),
            },
            "ai": {
                "enabled": False,
                "reason": "private_only",
                "provider": "gemini",
                "model": None,
                "max_calls_per_24h": 0,
            },
            "coach": {
                "max_model_calls": 0,
                "max_tool_calls": 0,
                "max_history_turns": 0,
                "max_turns": 0,
            },
        }

    @app.get("/api/players", response_model=list[Player])
    def players(source: Literal["demo", "riot"] = "demo") -> list[Player]:
        return [archive.player] if source == "riot" else []

    @app.get("/api/players/{player_id}/dashboard", response_model=Dashboard)
    def dashboard(
        player_id: str,
        limit: int = Query(default=20, ge=10, le=50),
        patch: str | None = Query(default=None, max_length=100),
        set_number: int | None = Query(default=None, ge=1, le=100),
        queue_id: int = 1100,
    ) -> Dashboard:
        player_scope(player_id)
        if limit not in {10, 20, 50} or queue_id not in {1090, 1100}:
            raise AppError(
                422, "invalid_filter", "Selecione 10, 20 ou 50 partidas e uma fila suportada."
            )
        return build_dashboard(
            archive.player,
            archive.matches,
            archive.synced_at,
            limit,
            patch,
            set_number,
            queue_id,
        )

    @app.get("/api/players/{player_id}/matches/{match_id}", response_model=Match)
    def match(player_id: str, match_id: str) -> Match:
        player_scope(player_id)
        for recorded in archive.matches:
            if recorded.id == match_id:
                return recorded
        raise AppError(404, "match_not_found", "Partida não disponível neste histórico.")

    @app.get("/api/portfolio/conversations", response_model=list[PublishedConversation])
    def conversations() -> list[PublishedConversation]:
        return archive.conversations

    @app.get("/api/portfolio/insight", response_model=PublishedInsight | None)
    def insight() -> PublishedInsight | None:
        return archive.insight

    @app.get("/api/portfolio/meta", response_model=MetaReport)
    def statistics(
        view: Literal["compositions", "champions", "items", "builds", "traits"] = "champions",
        sort: Literal["frequency", "average_placement", "top_four_rate"] = "frequency",
        character_id: str | None = Query(default=None, min_length=1, max_length=100),
        min_samples: int = Query(default=20, ge=10, le=1000),
    ) -> MetaReport:
        if character_id is not None and view in {"compositions", "traits"}:
            raise AppError(422, "invalid_filter", "Selecione campeões, itens ou builds.")
        return MetaQueries(database).report(
            archive.reference.set_number,
            archive.reference.patch,
            MetaQuery(
                view=view, sort=sort, character_id=character_id, min_samples=min_samples, top_k=8
            ),
            snapshot_id=archive.reference.snapshot_id,
        )

    return app
