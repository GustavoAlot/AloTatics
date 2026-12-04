from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_mode_does_not_require_credentials() -> None:
    settings = Settings(_env_file=None)

    assert settings.data_provider == "demo"
    assert settings.app_name == "AloTactics"
    assert "http://localhost:3000" in settings.cors_origins


def test_environment_overrides_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:3001"]')

    settings = Settings(_env_file=None)

    assert settings.app_env == "test"
    assert settings.cors_origins == ["http://localhost:3001"]


def test_dotenv_file_can_be_loaded_without_exposing_extra_values(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("APP_NAME=AloTactics Test\nUNUSED_SECRET=do-not-expose\n", encoding="utf-8")
    settings = Settings(_env_file=env_file)

    assert settings.app_name == "AloTactics Test"
    assert "do-not-expose" not in settings.model_dump_json()


def test_connected_mode_requires_explicit_enable_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_PROVIDER", "riot")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "localhost:3000",
        "ftp://localhost:3000",
        "http://localhost:3000/path",
        "http://user:secret@localhost:3000",
        "http://localhost:3000?query=1",
    ],
)
def test_cors_rejects_wildcards_and_invalid_origins(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins=[origin])


def test_secrets_are_excluded_from_configuration_serialization() -> None:
    settings = Settings(
        _env_file=None,
        riot_api_key="private-riot-key",
        database_url="private-db-url",
        gemini_api_key="private-gemini-key",
    )
    assert "private-riot-key" not in settings.model_dump_json()
    assert "private-db-url" not in settings.model_dump_json()
    assert "private-riot-key" not in repr(settings)
    assert "private-gemini-key" not in settings.model_dump_json()
    assert "private-gemini-key" not in repr(settings)


def test_invalid_model_configuration_does_not_print_input_values() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, gemini_chat_model="private-secret-in-wrong-field")
    assert "private-secret-in-wrong-field" not in str(error.value)


@pytest.mark.parametrize("provider,enabled", [("riot", True), ("riot", False), ("demo", True)])
def test_production_never_enables_connected_mode(provider: str, enabled: bool) -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            data_provider=provider,
            enable_riot_integration=enabled,
        )
