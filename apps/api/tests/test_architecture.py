"""Executable ownership rules for the modular monolith, without runtime dependencies."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
MODULES = APP / "modules"


def imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            result.add(node.module)
        elif isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
    return result


def test_foundation_does_not_depend_on_features_or_http() -> None:
    for path in (APP / "core").glob("*.py"):
        assert all(
            not name.startswith(("app.modules", "app.api", "app.main", "app.infrastructure"))
            for name in imports(path)
        ), path


@pytest.mark.parametrize("layer", ["service", "repository", "models", "schemas", "ports"])
def test_feature_layers_do_not_import_routes_or_concrete_generation(layer: str) -> None:
    for path in MODULES.glob(f"*/{layer}.py"):
        dependencies = imports(path)
        assert not any(
            name.startswith(("app.api", "app.main")) or name.endswith(".router")
            for name in dependencies
        ), path
        if layer in {"service", "ports", "schemas"}:
            assert "app.infrastructure.gemini" not in dependencies, path
            assert not any(".providers." in name for name in dependencies), path


def test_feature_dependencies_have_no_cycles_and_generation_is_independent() -> None:
    features = {path.name for path in MODULES.iterdir() if (path / "__init__.py").is_file()}
    graph = {feature: set() for feature in features}
    for feature in features:
        for path in (MODULES / feature).rglob("*.py"):
            for dependency in imports(path):
                if dependency.startswith("app.modules."):
                    target = dependency.split(".")[2]
                    if target != feature:
                        graph[feature].add(target)
    assert not graph["players"]
    assert not graph["generation"]
    assert not graph["knowledge"]
    assert graph["analytics"] <= {"players"}
    visited: set[str] = set()

    def visit(feature: str, stack: tuple[str, ...]) -> None:
        assert feature not in stack, " -> ".join((*stack, feature))
        if feature in visited:
            return
        for target in graph[feature]:
            visit(target, (*stack, feature))
        visited.add(feature)

    for feature in features:
        visit(feature, ())


def test_routes_share_policy_without_importing_other_routes() -> None:
    for path in MODULES.glob("*/router.py"):
        assert not any(name.endswith(".router") for name in imports(path)), path


def test_all_feature_tables_are_registered() -> None:
    from app.infrastructure.database import Base
    from app.model_registry import register_models

    register_models()
    assert set(Base.metadata.tables) == {
        "players",
        "player_matches",
        "ai_executions",
        "ai_analyses",
        "coach_conversations",
        "coach_turns",
        "knowledge_chunks",
        "embedding_executions",
        "query_embeddings",
        "evaluation_runs",
        "collected_lobbies",
        "rank_observations",
        "meta_collection_runs",
        "meta_lobbies",
        "meta_snapshots",
        "meta_stat_groups",
        "meta_candidates",
        "meta_snapshot_sources",
        "meta_jobs",
        "riot_request_state",
    }
