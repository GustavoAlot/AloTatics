from dataclasses import dataclass
from typing import Any, Literal, Protocol

from google.genai import types

from app.modules.generation.schemas import TokenUsage


@dataclass(frozen=True)
class Generation:
    text: str
    usage: TokenUsage
    actual_model: str | None = None
    finish_reason: str | None = None


class StructuredGenerationProvider(Protocol):
    async def generate(self, system: str, context: str, schema: dict[str, Any]) -> Generation: ...
    async def close(self) -> None: ...


ProbeMode = Literal[
    "plain",
    "json",
    "json_controls",
    "json_large_output",
    "diagnosis_small",
    "diagnosis_status",
    "diagnosis_full",
    "diagnosis_flat",
    "diagnosis_short",
]
PROBE_TEXT = "Reply with the single word OK."
PROBE_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"status": {"type": "string", "enum": ["OK"]}},
    "required": ["status"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class ConnectivityRequest:
    """Server-owned experiment input, never an arbitrary HTTP request contract."""

    text: str = PROBE_TEXT
    system: str | None = None
    schema: dict[str, Any] | None = None
    max_output_tokens: int = 64
    generation_controls: bool = False


class ConnectivityProvider(Protocol):
    async def probe(self, request: ConnectivityRequest | None = None) -> Generation: ...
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
        allowed_tools: list[str] | None = None,
    ) -> CoachGeneration: ...
    async def close(self) -> None: ...
