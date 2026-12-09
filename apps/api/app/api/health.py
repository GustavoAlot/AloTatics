from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.core.config import Settings
from app.core.errors import AppError
from app.infrastructure.database import Database

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: Literal["development", "test", "production"]
    data_provider: Literal["demo", "riot"]
    phase: Literal[5] = 5


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    """Liveness only: no database, Riot or model inference is called."""
    settings: Settings = request.app.state.settings
    return HealthResponse(
        service=f"{settings.app_name} API",
        version=__version__,
        environment=settings.app_env,
        data_provider=settings.data_provider,
    )


@router.get("/health/ready")
def readiness(request: Request) -> dict[str, str]:
    """Readiness verifies persistence/schema, without provider calls or private data."""
    database: Database = request.app.state.database
    try:
        with database.engine.connect() as connection:
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            if revision != "0009":
                raise AppError(503, "schema_not_ready", "O serviço está sendo atualizado.")
    except SQLAlchemyError:
        raise AppError(503, "database_not_ready", "O serviço está indisponível.") from None
    return {"status": "ready", "schema": "0009"}
