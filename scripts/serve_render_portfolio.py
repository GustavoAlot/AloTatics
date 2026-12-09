"""Render runtime: serve the build-installed snapshot. No downloads, dotenv or providers."""

import os
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))

from app.modules.demo.archive import checked_sha
from app.modules.demo.portfolio_app import create_portfolio_app


def main() -> None:
    sha = checked_sha(os.environ.get("PORTFOLIO_ARCHIVE_SHA256", ""))
    origins = [
        value.strip()
        for value in os.environ.get("WEB_ORIGIN", "").split(",")
        if value.strip()
    ]
    if any(not origin.startswith("https://") for origin in origins):
        raise ValueError("Hosted browser origins must use HTTPS")
    port = int(os.environ.get("PORT", "10000"))
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be a valid TCP port")
    app = create_portfolio_app(ROOT / ".artifacts/portfolio/releases" / sha, origins)
    uvicorn.run(
        app, host="0.0.0.0", port=port, access_log=False, timeout_graceful_shutdown=3
    )


if __name__ == "__main__":
    main()
