"""Request size and anonymous local-session controls; sessions are NOT authentication."""

import asyncio
import hashlib
from uuid import UUID, uuid4

from fastapi import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import AppError
from app.core.observability import RequestTrace, emit_event, trace_context


def session_hash(request: Request) -> str:
    raw = request.headers.get("X-Session-ID")
    if raw is None:
        raw = "local-default"
    else:
        try:
            raw = str(UUID(raw))
        except ValueError:
            raise AppError(422, "invalid_session", "Identificador de sessão inválido.") from None
    return hashlib.sha256(f"alotactics-session:{raw}".encode()).hexdigest()


class RequestSizeMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int):
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return
        body = bytearray()
        status, code = 413, "request_too_large"
        try:
            async with asyncio.timeout(10):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > self.max_bytes:
                        break
                    body.extend(chunk)
                    if not message.get("more_body", False):
                        status = 200
                        break
        except TimeoutError:
            status, code = 408, "request_body_timeout"
        if status == 200:
            consumed = False

            async def replay() -> Message:
                nonlocal consumed
                if consumed:
                    return await receive()
                consumed = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            await self.app(scope, replay, send)
            return
        identifier = str(uuid4())
        token = trace_context.set(RequestTrace(identifier))
        try:
            emit_event("request_rejected", status=status, error_code=code)
        finally:
            trace_context.reset(token)
        response = JSONResponse(
            status_code=status,
            headers={"X-Request-ID": identifier, "Cache-Control": "no-store"},
            content={
                "error": {
                    "code": code,
                    "message": "A solicitação excedeu os limites de tamanho ou tempo.",
                    "request_id": identifier,
                }
            },
        )
        await response(scope, receive, send)
