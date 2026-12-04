from typing import Literal

from app.core.config import Settings
from app.modules.generation.schemas import AICapability


def ai_capability(settings: Settings) -> AICapability:
    reason: Literal["ready", "disabled", "missing_key", "missing_model", "private_only"] = "ready"
    if settings.app_env == "production":
        reason = "private_only"
    elif not settings.enable_ai_generation:
        reason = "disabled"
    elif not settings.gemini_api_key.get_secret_value().strip():
        reason = "missing_key"
    elif not settings.gemini_chat_model:
        reason = "missing_model"
    return AICapability(
        enabled=reason == "ready",
        reason=reason,
        model=settings.gemini_chat_model or None,
        max_calls_per_24h=settings.ai_max_calls_per_24h,
    )
