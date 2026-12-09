"""Explicit ORM composition for the single versioned database."""

from importlib import import_module

MODEL_MODULES = ("players", "generation", "diagnostics", "coach", "knowledge", "activity", "meta")


def register_models() -> None:
    for feature in MODEL_MODULES:
        import_module(f"app.modules.{feature}.models")
