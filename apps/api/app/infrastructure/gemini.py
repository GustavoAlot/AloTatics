import logging
import ssl
from copy import deepcopy
from typing import Any

import httpx2 as httpx
from google import genai
from google.genai import errors, types

from app.core.config import Settings
from app.core.errors import AppError
from app.core.http import retry_seconds
from app.core.observability import emit_event
from app.modules.generation.ports import (
    CoachGeneration,
    ConnectivityRequest,
    Generation,
)
from app.modules.generation.schemas import TokenUsage

logging.getLogger("google_genai").setLevel(logging.WARNING)


def _api_failure_category(error: errors.APIError) -> str:
    # Inspect in RAM; only a finite category is logged, never upstream text or payloads.
    message = error.message.casefold() if isinstance(error.message, str) else ""
    if "overload" in message or "high demand" in message:
        return "capacity"
    if "decode_preempted" in message:
        return "generation_preempted"
    if "internal" in message:
        return "provider_internal"
    return "unspecified"


def _log_transport_failure(error: BaseException) -> None:
    """Log bounded error types/codes only: messages can contain credentials or private URLs."""
    pending = [error]
    seen: set[int] = set()
    details: list[str] = []
    while pending and len(seen) < 16:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        detail = type(current).__name__
        if isinstance(current, OSError):
            detail += f"(errno={current.errno},winerror={getattr(current, 'winerror', None)})"
        if isinstance(current, ssl.SSLCertVerificationError):
            detail += f"(verify_code={current.verify_code})"
        details.append(detail)
        if isinstance(current, BaseExceptionGroup):
            pending.extend(current.exceptions)
        cause = current.__cause__ or current.__context__
        if cause is not None:
            pending.append(cause)
    emit_event("gemini_transport_failure", level=logging.WARNING, error_chain=details)


class GeminiProvider:
    def __init__(self, settings: Settings, client: genai.Client | None = None):
        self.settings = settings
        self.client = client

    def get_client(self) -> genai.Client:
        if self.client is None:
            self.client = genai.Client(
                api_key=self.settings.gemini_api_key.get_secret_value(),
                enterprise=False,
                http_options=types.HttpOptions(
                    timeout=int(self.settings.ai_timeout_seconds * 1000),
                    retry_options=types.HttpRetryOptions(attempts=1),
                    client_args={"trust_env": False},
                    async_client_args={"trust_env": False},
                ),
            )
        return self.client

    async def generate(self, system: str, context: str, schema: dict[str, Any]) -> Generation:
        response = await self._request(
            context,
            types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_json_schema=schema,
                max_output_tokens=self.settings.ai_max_output_tokens,
                tools=[],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                thinking_config=types.ThinkingConfig(include_thoughts=False),
            ),
        )
        candidate = response.candidates[0] if response.candidates else None
        finish = candidate.finish_reason.value if candidate and candidate.finish_reason else None
        return Generation(response.text or "", self.usage(response), response.model_version, finish)

    async def probe(self, request: ConnectivityRequest | None = None) -> Generation:
        # Named server-owned checks share this instance/client and normal error handling.
        request = request or ConnectivityRequest()
        config = types.GenerateContentConfig(
            system_instruction=request.system,
            max_output_tokens=request.max_output_tokens,
            response_mime_type="application/json" if request.schema is not None else None,
            response_json_schema=deepcopy(request.schema),
        )
        if request.generation_controls:
            config.tools = []
            config.automatic_function_calling = types.AutomaticFunctionCallingConfig(disable=True)
            config.thinking_config = types.ThinkingConfig(include_thoughts=False)
        response = await self._request(
            request.text,
            config,
        )
        candidate = response.candidates[0] if response.candidates else None
        finish = candidate.finish_reason.value if candidate and candidate.finish_reason else None
        return Generation(response.text or "", self.usage(response), response.model_version, finish)

    async def step(
        self,
        system: str,
        contents: list[types.Content],
        declarations: list[dict[str, Any]],
        *,
        final_only: bool,
        allowed_tools: list[str] | None = None,
    ) -> CoachGeneration:
        response = await self._request(
            contents,
            types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=self.settings.coach_max_output_tokens,
                tools=[
                    types.Tool(
                        function_declarations=[
                            types.FunctionDeclaration.model_validate(declaration)
                            for declaration in declarations
                        ]
                    )
                ],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                tool_config=types.ToolConfig(
                    function_calling_config=types.FunctionCallingConfig(
                        mode=types.FunctionCallingConfigMode.ANY,
                        allowed_function_names=["finish_coaching"] if final_only else allowed_tools,
                    )
                ),
                thinking_config=types.ThinkingConfig(include_thoughts=False),
            ),
        )
        candidate = response.candidates[0] if response.candidates else None
        finish = candidate.finish_reason.value if candidate and candidate.finish_reason else None
        return CoachGeneration(
            candidate.content if candidate and candidate.content else types.Content(role="model"),
            self.usage(response),
            response.model_version,
            finish,
        )

    async def _request(
        self,
        contents: str | list[types.Content],
        config: types.GenerateContentConfig,
    ) -> types.GenerateContentResponse:
        try:
            response = await self.get_client().aio.models.generate_content(
                model=self.settings.gemini_chat_model,
                contents=contents,
                config=config,
            )
        except errors.APIError as error:
            status = (
                error.status
                if isinstance(error.status, str)
                and error.status
                in {
                    "UNAVAILABLE",
                    "INTERNAL",
                    "RESOURCE_EXHAUSTED",
                    "INVALID_ARGUMENT",
                    "PERMISSION_DENIED",
                    "NOT_FOUND",
                    "UNAUTHENTICATED",
                    "DEADLINE_EXCEEDED",
                }
                else None
            )
            emit_event(
                "gemini_api_failure",
                level=logging.WARNING,
                http_status=error.code,
                upstream_status=status,
                failure_category=_api_failure_category(error),
            )
            if error.code == 429:
                header = (
                    error.response.headers.get("Retry-After")
                    if error.response is not None
                    else None
                )
                raise AppError(
                    429,
                    "ai_quota_exhausted",
                    "A cota do Gemini está esgotada ou temporariamente limitada. "
                    "O histórico continua disponível.",
                    retry_seconds(header),
                ) from None
            if error.code in {400, 401, 403}:
                raise AppError(
                    503,
                    "ai_configuration_error",
                    "O Gemini recusou a configuração. "
                    "Confira chave, permissões e suporte do modelo no backend.",
                ) from None
            if error.code == 404:
                raise AppError(
                    503,
                    "ai_model_unavailable",
                    "O modelo configurado não está disponível. "
                    "Atualize GEMINI_CHAT_MODEL no backend.",
                ) from None
            if error.code == 503:
                header = (
                    error.response.headers.get("Retry-After")
                    if error.response is not None
                    else None
                )
                raise AppError(
                    503,
                    "ai_provider_unavailable",
                    "O serviço do Gemini retornou uma falha temporária (HTTP 503). "
                    "Aguarde o intervalo e tente enviar novamente.",
                    retry_seconds(header),
                ) from None
            raise AppError(
                503,
                "ai_provider_unavailable",
                "O Gemini está indisponível. Tente novamente mais tarde.",
            ) from None
        except (httpx.TimeoutException, TimeoutError):
            raise AppError(
                504,
                "ai_timeout",
                "O Gemini demorou demais. Nenhuma resposta incompleta foi publicada.",
            ) from None
        except httpx.RequestError as error:
            _log_transport_failure(error)
            raise AppError(
                503, "ai_provider_unavailable", "Não foi possível conectar ao Gemini."
            ) from None
        return response

    @staticmethod
    def usage(response: types.GenerateContentResponse) -> TokenUsage:
        usage = response.usage_metadata
        return TokenUsage(
            input_tokens=usage.prompt_token_count if usage else None,
            output_tokens=usage.candidates_token_count if usage else None,
            thinking_tokens=usage.thoughts_token_count if usage else None,
            total_tokens=usage.total_token_count if usage else None,
        )

    async def close(self) -> None:
        if self.client is not None:
            await self.client.aio.aclose()
            self.client.close()
