"""Validated backend configuration, independent of the shell's working directory."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = Field(default="AloTactics", min_length=1, max_length=80)
    app_env: Literal["development", "test", "production"] = "development"
    log_file: Path | None = None
    log_max_bytes: int = Field(default=5_000_000, ge=100_000, le=100_000_000)
    log_backup_count: int = Field(default=5, ge=1, le=20)
    data_provider: Literal["demo", "riot"] = "demo"
    enable_riot_integration: bool = False
    riot_api_key: SecretStr = Field(default=SecretStr(""), exclude=True, repr=False)
    riot_default_platform: Literal["BR1"] = "BR1"
    database_url: SecretStr = Field(default=SecretStr(""), exclude=True, repr=False)
    max_matches_per_sync: int = Field(default=50, ge=10, le=50)
    riot_request_interval_seconds: float = Field(default=1.3, ge=0, le=120)
    riot_timeout_seconds: float = Field(default=8, gt=0, le=30)
    riot_max_retries: int = Field(default=2, ge=0, le=3)
    sync_cache_seconds: int = Field(default=60, ge=0, le=3600)
    meta_execution_mode: Literal["embedded", "worker"] = "embedded"
    meta_max_games_per_run: int = Field(default=1000, ge=10, le=100000)
    meta_max_requests_per_run: int = Field(default=2000, ge=5, le=250000)
    meta_max_seeds: int = Field(default=50, ge=1, le=5000)
    meta_max_history_pages: int = Field(default=3, ge=1, le=100)
    meta_source_capacity: int = Field(default=2000, ge=1000, le=1000000)
    meta_max_group_rows: int = Field(default=500000, ge=1000, le=5000000)
    meta_compute_seconds: int = Field(default=120, ge=1, le=600)
    meta_source_batch_size: int = Field(default=100, ge=1, le=1000)
    ai_provider: Literal["gemini"] = "gemini"
    enable_ai_generation: bool = False
    gemini_api_key: SecretStr = Field(default=SecretStr(""), exclude=True, repr=False)
    gemini_chat_model: str = Field(default="", max_length=100)
    ai_timeout_seconds: float = Field(default=60, ge=5, le=120)
    ai_max_output_tokens: int = Field(default=8192, ge=1024, le=8192)
    ai_max_context_chars: int = Field(default=16000, ge=2000, le=24000)
    ai_max_calls_per_24h: int = Field(default=10, ge=1, le=1000)
    ai_min_interval_seconds: int = Field(default=15, ge=0, le=3600)
    ai_cache_seconds: int = Field(default=86400, ge=0, le=604800)
    ai_session_max_calls_per_24h: int = Field(default=20, ge=1, le=1000)
    max_request_body_bytes: int = Field(default=32768, ge=4096, le=65536)
    coach_max_model_calls: int = Field(default=3, ge=2, le=4)
    coach_max_tool_calls: int = Field(default=4, ge=1, le=6)
    coach_max_output_tokens: int = Field(default=2048, ge=512, le=4096)
    coach_max_context_chars: int = Field(default=24000, ge=6000, le=48000)
    coach_max_history_turns: int = Field(default=4, ge=0, le=8)
    coach_max_turns: int = Field(default=30, ge=1, le=50)
    coach_timeout_seconds: float = Field(default=120, ge=10, le=180)
    coach_tool_timeout_seconds: float = Field(default=3, ge=0.1, le=10)
    enable_knowledge_embeddings: bool = False
    gemini_embedding_model: str = Field(default="", max_length=100)
    embedding_dimensions: int = Field(default=768, ge=128, le=3072)
    embedding_max_calls_per_24h: int = Field(default=20, ge=1, le=100)
    knowledge_min_similarity: float = Field(default=0.55, ge=0, le=1)

    @field_validator("gemini_embedding_model")
    @classmethod
    def validate_embedding_model(cls, value: str) -> str:
        import re

        value = value.strip()
        if value and not re.fullmatch(r"(?:models/)?gemini-embedding-[a-z0-9._-]+", value):
            raise ValueError("Configure an embedding model identifier, not a URL")
        return value

    @field_validator("gemini_chat_model")
    @classmethod
    def validate_chat_model(cls, value: str) -> str:
        import re

        value = value.strip()
        if value and not re.fullmatch(r"(?:models/)?gemini-[a-z0-9][a-z0-9._-]*", value):
            raise ValueError("Configure a Gemini model identifier, not a URL or credential")
        return value

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, origins: list[str]) -> list[str]:
        from urllib.parse import urlsplit

        for origin in origins:
            parsed = urlsplit(origin)
            _ = parsed.port
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("CORS origins must be explicit HTTP(S) origins without paths")
        return origins

    @model_validator(mode="after")
    def guard_connected_mode(self) -> "Settings":
        if self.app_env == "production":
            if self.meta_execution_mode != "embedded":
                raise ValueError("The public fixture cannot enable a private collector worker")
            if (
                self.riot_api_key.get_secret_value().strip()
                or self.gemini_api_key.get_secret_value().strip()
            ):
                raise ValueError("Public demo must not load provider credentials")
            if self.enable_ai_generation or self.enable_knowledge_embeddings:
                raise ValueError("Public demo cannot enable live provider calls")
            if not self.database_url.get_secret_value().strip():
                raise ValueError("Public demo requires an explicitly prepared isolated database")
        if self.app_env == "production" and (
            self.enable_riot_integration or self.data_provider == "riot"
        ):
            raise ValueError("Connected mode is restricted to private development")
        if self.data_provider == "riot" and not self.enable_riot_integration:
            raise ValueError("Enable the private Riot integration explicitly before selecting it")
        return self

    @property
    def resolved_log_file(self) -> Path | None:
        if self.log_file is not None:
            return self.log_file
        if self.app_env == "development":
            return REPOSITORY_ROOT / ".artifacts" / "logs" / "api.jsonl"
        return None  # Hosted environments must configure a collector or explicit persistent file.

    @property
    def resolved_database_url(self) -> str:
        configured = self.database_url.get_secret_value().strip()
        if configured:
            if not configured.startswith(("sqlite+pysqlite:", "postgresql+psycopg:")):
                raise ValueError("Use sqlite+pysqlite or postgresql+psycopg for DATABASE_URL")
            return configured
        directory = REPOSITORY_ROOT / ".artifacts"
        directory.mkdir(exist_ok=True)
        return f"sqlite+pysqlite:///{(directory / 'alotactics.db').as_posix()}"
