"""Explicit GET-only public smoke check. No provider calls, writes or credentials."""

import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener


def origin(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
        or not parsed.hostname
        or (
            parsed.scheme != "https"
            and not (
                parsed.scheme == "http"
                and parsed.hostname in {"127.0.0.1", "localhost"}
            )
        )
    ):
        raise ValueError(
            "Use an HTTPS origin, or a loopback HTTP origin for local verification"
        )
    return value.rstrip("/")


def verify(api_url: str, web_url: str) -> dict[str, object]:
    api, web = origin(api_url), origin(web_url)
    opener = build_opener(ProxyHandler({}))

    def get(path: str, browser_origin: str | None = None):
        request = Request(
            api + path, headers={"Origin": browser_origin} if browser_origin else {}
        )
        with opener.open(request, timeout=15) as response:
            data = response.read(2_000_001)
            if len(data) > 2_000_000:
                raise ValueError("Public response exceeds the smoke-check budget")
            return json.loads(data), response.headers

    deadline = time.monotonic() + 90
    while True:
        try:
            ready, _ = get("/health/ready")
            if ready != {"status": "ready", "schema": "portfolio-v1"}:
                raise ValueError("This is not the read-only portfolio API")
            break
        except (URLError, TimeoutError, json.JSONDecodeError):
            if time.monotonic() >= deadline:
                raise ValueError("Portfolio API did not become ready") from None
            time.sleep(min(3, max(0, deadline - time.monotonic())))
    config, headers = get("/api/config", web)
    if config.get("mode") != "public_demo" or not config.get("portfolio"):
        raise ValueError("Wrong application mode")
    if config["riot_enabled"] or config["ai"]["enabled"]:
        raise ValueError("Live providers must remain disabled")
    if headers.get("Access-Control-Allow-Origin") != web:
        raise ValueError("Configure WEB_ORIGIN with the actual Vercel origin")
    _, foreign = get("/api/config", "https://unrelated.invalid")
    if foreign.get("Access-Control-Allow-Origin") is not None:
        raise ValueError("Unexpected foreign-origin access")
    document, _ = get("/openapi.json")
    if any(
        set(methods) - {"get", "parameters"} for methods in document["paths"].values()
    ):
        raise ValueError("The public portfolio unexpectedly declares write routes")
    for path in ("/api/lab", "/api/internal/meta/collection", "/api/knowledge"):
        try:
            get(path)
        except HTTPError as error:
            if error.code == 404:
                continue
        raise ValueError("A private administrative route is unexpectedly available")
    examples, _ = get("/api/portfolio/conversations")
    insight, _ = get("/api/portfolio/insight")
    stats, _ = get("/api/portfolio/meta")
    player = config["published_players"][0]["id"]
    dashboard, _ = get(f"/api/players/{player}/dashboard")
    for path in ("/overview", "/history", "/coach", "/insights", "/privacy"):
        with opener.open(web + path, timeout=15) as response:
            if response.status != 200:
                raise ValueError("A portfolio page is unavailable")
    return {
        "status": "passed",
        "reference_games": stats["sample"]["game_count"],
        "stored_matches": dashboard["stored_matches"],
        "examples": len(examples),
        "saved_answers": sum(len(example["turns"]) for example in examples),
        "insight_recorded_at": insight["created_at"] if insight else None,
        "read_only": True,
        "private_routes_blocked": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", required=True)
    parser.add_argument("--web", required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.api, args.web), sort_keys=True))


if __name__ == "__main__":
    main()
