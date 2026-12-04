"""Actual HTTP checks for the isolated read-only candidate; never calls external providers."""

import argparse
import json
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8001")
    args = parser.parse_args()
    if urlsplit(args.api_url).hostname not in {"localhost", "127.0.0.1"}:
        parser.error("Use a local candidate; this command does not publish anything")

    def request(path: str, data: dict[str, object] | None = None) -> tuple[int, object]:
        req = Request(
            args.api_url + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(req, timeout=10) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.load(error)

    code, config = request("/api/config")
    assert (
        code == 200
        and config["mode"] == "public_demo"
        and not config["ai"]["enabled"]
        and not config["riot_enabled"]
    )
    for path in [
        "/health",
        "/api/players",
        "/api/players/demo-luna/dashboard",
        "/api/knowledge",
        "/api/demo/coach-example",
    ]:
        assert request(path)[0] == 200, path
    for path, data in [
        ("/api/lab", None),
        ("/api/players?source=riot", None),
        ("/api/players/demo-luna/conversations", None),
        ("/api/players/demo-luna/diagnosis", {}),
        ("/api/knowledge/index", {}),
        ("/api/knowledge/search", {"query": "Revisar dados"}),
    ]:
        assert request(path, data)[0] == 403, path
    assert (
        request(
            "/api/players/sync",
            {
                "provider": "demo",
                "game_name": "Luna Estratégica",
                "tag_line": "DEMO",
                "limit": 20,
            },
        )[0]
        == 200
    )
    assert (
        request(
            "/api/players/sync",
            {"provider": "demo", "game_name": "invented", "tag_line": "DEMO"},
        )[0]
        == 404
    )
    print(
        "PASS public candidate: fixture reads, recorded example, fixed cached lookup; private/live routes blocked."
    )


if __name__ == "__main__":
    main()
