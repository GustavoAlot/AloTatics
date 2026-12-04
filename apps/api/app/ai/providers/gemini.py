import logging
import ssl
from dataclasses import dataclass
from typing import Any, Protocol

import httpx2 as httpx
from google import genai
from google.genai import errors, types

from app.core.config import Settings
from app.core.errors import AppError
from app.core.observability import emit_event
from app.integrations.riot import retry_seconds
from app.schemas.diagnosis import TokenUsage

logging.getLogger("google_genai").setLevel(logging.WARNING)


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


@dataclass(frozen=True)
class Generation:
    text: str
    usage: TokenUsage
    actual_model: str | None = None
    finish_reason: str | None = None


class StructuredGenerationProvider(Protocol):
    async def generate(self, system: str, context: str, schema: dict[str, Any]) -> Generation: ...
    async def close(self) -> None: ...


@dataclass(frozen=True)
class CoachGeneration:
    content: types.Content
    usage: TokenUsage
    actual_model: str | None = None
    finish_reason: str | None = None


class CoachGenerationProvider(Protocol):
    async def step(
        self,
        system: str,
        contents: list[types.Content],
        declarations: list[dict[str, Any]],
        *,
        final_only: bool,
    ) -> CoachGeneration: ...
    async def close(self) -> None: ...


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

    async def step(
        self,
        system: str,
        contents: list[types.Content],
        declarations: list[dict[str, Any]],
        *,
        final_only: bool,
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
                        allowed_function_names=["finish_coaching"] if final_only else None,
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
            emit_event("gemini_api_failure", level=logging.WARNING, http_status=error.code)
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
