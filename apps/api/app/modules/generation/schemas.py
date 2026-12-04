from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core.schemas import StrictModel


class TokenUsage(StrictModel):
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    thinking_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)


class AIExecution(StrictModel):
    id: str
    provider: Literal["gemini"] = "gemini"
    requested_model: str
    actual_model: str | None
    prompt_id: str
    prompt_version: str
    status: str
    error_code: str | None
    created_at: datetime
    latency_ms: int
    context_chars: int
    usage: TokenUsage
    finish_reason: str | None


class AICapability(StrictModel):
    enabled: bool
    reason: Literal["ready", "disabled", "missing_key", "missing_model", "private_only"]
    provider: Literal["gemini"] = "gemini"
    model: str | None
    max_calls_per_24h: int
