"""Package an explicit source allowlist for review; no deploy, Git push, .env or private DB."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def source_paths() -> list[Path]:
    roots = [
        ROOT / "apps/api/app",
        ROOT / "apps/api/tests",
        ROOT / "apps/api/migrations",
        ROOT / "apps/web/src",
        ROOT / "apps/web/tests",
        ROOT / ".github",
        ROOT / "data/fixtures",
        ROOT / "scripts",
        ROOT / "docs",
    ]
    allowed = []
    for directory in roots:
        for path in directory.rglob("*"):
            if (
                path.is_file()
                and path.suffix.lower()
                in {
                    ".py",
                    ".json",
                    ".md",
                    ".toml",
                    ".ts",
                    ".tsx",
                    ".mjs",
                    ".mts",
                    ".css",
                    ".svg",
                    ".yml",
                    ".yaml",
                }
                and not path.name.startswith(".env")
                and not any(
                    part in {"__pycache__", ".pytest_cache", ".mypy_cache"}
                    for part in path.parts
                )
            ):
                allowed.append(path)
    for pattern in [
        "package.json",
        ".env.example",
        ".gitignore",
        ".gitattributes",
        ".editorconfig",
        "docker-compose.yml",
        "package-lock.json",
        ".prettierrc.json",
        ".prettierignore",
        "README.md",
        "ROADMAP.md",
        "TASKS.md",
        "AGENTS.md",
        "render.yaml",
        "apps/api/pyproject.toml",
        "apps/api/requirements.lock",
        "apps/web/AGENTS.md",
        "apps/web/.env.local.example",
        "apps/web/*.json",
        "apps/web/*.ts",
        "apps/web/*.mjs",
        "apps/web/*.mts",
    ]:
        allowed.extend(path for path in ROOT.glob(pattern) if path.is_file())
    return sorted(set(allowed))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / ".artifacts/public-demo-candidate.zip"
    )
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / ".artifacts"):
        parser.error(
            "Put the review artifact inside the workspace .artifacts directory"
        )
    if output.exists():
        parser.error(
            "Choose a new archive name; existing artifacts are not overwritten"
        )
    output.parent.mkdir(exist_ok=True)
    paths = source_paths()
    manifest = {
        "mode": "credential_free_read_only_demo",
        "files": {
            str(path.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in paths
        },
        "external_actions_performed": [],
        "release_gates_pending": [
            "owner approval",
            "Riot product registration/policy decision",
            "browser accessibility/visual QA",
            "hosted smoke check",
            "actual hosting account limits review",
        ],
        "live_ai_enabled": False,
        "private_database_included": False,
    }
    with ZipFile(output, "x", ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("demo-manifest.json", json.dumps(manifest, indent=2))
    print(
        json.dumps(
            {
                "files": len(paths),
                "archive": str(output),
                "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    main()
