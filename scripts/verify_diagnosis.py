"""Explicit live demo diagnosis through the existing local API, preserving its locks/budgets."""

import argparse
import json
from urllib.parse import urlsplit

import httpx2 as httpx
from app.modules.diagnostics.schemas import DiagnosisState
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.schemas import SyncResult
from pydantic import ValidationError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profile", choices=["demo-luna", "demo-caio"], default="demo-luna"
    )
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--refresh", action="store_true", help="Explicitly request new inference"
    )
    args = parser.parse_args()
    url = urlsplit(args.api_url)
    if (
        url.hostname not in {"127.0.0.1", "localhost"}
        or url.scheme not in {"http", "https"}
        or url.username
        or url.password
        or url.query
        or url.fragment
        or url.path not in {"", "/"}
    ):
        parser.error("Use a local API URL without credentials or extra path/query")
    profile = next(
        item for item in DemoMatchProvider().players if item.id == args.profile
    )
    try:
        with httpx.Client(timeout=130, trust_env=False) as client:
            response = client.post(
                args.api_url.rstrip("/") + "/api/players/sync",
                json={
                    "provider": "demo",
                    "game_name": profile.game_name,
                    "tag_line": profile.tag_line,
                    "region": "BR1",
                    "limit": 20,
                },
            )
            response.raise_for_status()
            SyncResult.model_validate(response.json())
            response = client.post(
                args.api_url.rstrip("/") + f"/api/players/{profile.id}/diagnosis",
                json={"limit": 20, "refresh": args.refresh},
            )
            response.raise_for_status()
            state = DiagnosisState.model_validate(response.json())
        report = state.report
        if report is None:
            raise ValueError("No report")
        print(
            json.dumps(
                {
                    "status": "ok",
                    "source": report.source,
                    "cached": state.cached,
                    "sample_size": report.sample_size,
                    "actual_model": report.execution.actual_model,
                    "latency_ms": report.execution.latency_ms,
                    "usage": report.execution.usage.model_dump(),
                }
            )
        )
        return 0
    except (httpx.HTTPError, ValidationError, ValueError):
        print(
            json.dumps(
                {
                    "status": "error",
                    "message": "Check the running local API and its safe logs.",
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
