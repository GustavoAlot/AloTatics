"""Redacted operational events and request-to-execution correlation."""

import json
import logging
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler

from app.core.config import Settings


@dataclass
class RequestTrace:
    request_id: str
    execution_ids: list[str] = field(default_factory=list)
    error_code: str | None = None


trace_context: ContextVar[RequestTrace | None] = ContextVar("request_trace", default=None)
logger = logging.getLogger("alotactics.events")


def request_id() -> str | None:
    trace = trace_context.get()
    return trace.request_id if trace else None


def bind_execution(execution_id: str) -> None:
    trace = trace_context.get()
    if trace is not None and execution_id not in trace.execution_ids:
        trace.execution_ids.append(execution_id)


def emit_event(event: str, *, level: int = logging.INFO, **fields: object) -> None:
    """Call with server-owned metadata only, never exception bodies or user text."""
    trace = trace_context.get()
    record = {
        "timestamp": datetime.now(UTC).isoformat(),
        "event": event,
        "request_id": request_id(),
        "execution_ids": list(trace.execution_ids) if trace else [],
        **fields,
    }
    logger.log(level, json.dumps(record, ensure_ascii=True, allow_nan=False))


def configure_logging(settings: Settings) -> RotatingFileHandler | None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    namespace = logging.getLogger("alotactics")
    namespace.setLevel(logging.INFO)
    path = settings.resolved_log_file
    if path is None:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    target = str(path.resolve())
    if any(
        isinstance(handler, RotatingFileHandler) and handler.baseFilename == target
        for handler in namespace.handlers
    ):
        return None
    handler = RotatingFileHandler(
        target,
        maxBytes=settings.log_max_bytes,
        backupCount=settings.log_backup_count,
        encoding="utf-8",
        delay=True,
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    namespace.addHandler(handler)
    return handler


def release_logging(handler: RotatingFileHandler | None) -> None:
    if handler is not None:
        logging.getLogger("alotactics").removeHandler(handler)
        handler.close()
