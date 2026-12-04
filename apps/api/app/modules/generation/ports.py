from dataclasses import dataclass
from typing import Any, Protocol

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
