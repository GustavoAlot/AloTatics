"""Serve the credential-free read-only public-demo candidate, without reading root .env."""

import argparse
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import Settings
from app.main import create_app

from scripts.prepare_public_demo import prepare


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--origin", action="append", default=[])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    if not args.database.exists():
        prepare(args.database)
    config = Settings(
        _env_file=None,
        app_env="production",
        data_provider="demo",
        enable_riot_integration=False,
        enable_ai_generation=False,
        enable_knowledge_embeddings=False,
        riot_api_key="",
        gemini_api_key="",
        database_url=f"sqlite+pysqlite:///{args.database.resolve().as_posix()}",
        cors_origins=args.origin or ["http://127.0.0.1:3001"],
    )
    uvicorn.run(create_app(config), host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()
