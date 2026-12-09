"""Serve only reviewed portfolio artifacts; never loads dotenv, Riot or Gemini."""

import argparse
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api"))

from app.modules.demo.portfolio_app import create_portfolio_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--origin", action="append", default=[])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    app = create_portfolio_app(
        args.directory,
        args.origin or ["http://127.0.0.1:3001", "http://localhost:3001"],
    )
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        access_log=False,
        timeout_graceful_shutdown=3,
    )


if __name__ == "__main__":
    main()
