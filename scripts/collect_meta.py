"""Control the explicit private collector through the running local API; no keys in CLI."""

import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

BASE = "http://127.0.0.1:8000/api/internal/meta/collection"


def call(
    url: str, body: dict[str, object] | None = None, *, timeout: int = 20
) -> dict[str, object] | None:
    request = Request(
        url,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with build_opener(ProxyHandler({})).open(request, timeout=timeout) as response:
            result: dict[str, object] | None = json.load(response)
            return result
    except HTTPError as error:
        payload = json.load(error)
        print(
            json.dumps(
                {
                    "http_status": error.code,
                    "error": payload.get("error", {}).get("code"),
                }
            )
        )
        raise SystemExit(1) from None
    except (URLError, TimeoutError, OSError):
        print(
            '{"error":"local_api_unreachable","message":"Start the API and check job status before retrying; no automatic retry."}'
        )
        raise SystemExit(1) from None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--status", action="store_true")
    mode.add_argument("--resume")
    mode.add_argument("--pause")
    mode.add_argument("--rebuild", action="store_true")
    parser.add_argument("--set", dest="set_number", type=int)
    parser.add_argument("--patch")
    parser.add_argument("--target", type=int, default=1000)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--max-requests", type=int, default=1500)
    parser.add_argument("--wait", action="store_true")
    parser.add_argument("--wait-seconds", type=int, default=3600)
    args = parser.parse_args()
    if args.wait_seconds < 1:
        parser.error("--wait-seconds must be positive")
    poll_url = BASE
    if args.rebuild:
        if args.set_number is None:
            parser.error("--set is required for rebuilding a saved reference")
        from urllib.parse import urlencode

        filters = {"set_number": str(args.set_number)}
        if args.patch:
            filters["patch"] = args.patch
        root = BASE.removesuffix("/collection")
        capacity = call(root + "/capacity") or {}
        if capacity.get("execution_mode") == "worker":
            state = call(
                root + "/jobs/rebuild",
                {"set_number": args.set_number, "patch": args.patch},
            )
            if state:
                poll_url = root + "/jobs/" + str(state["id"])
        else:
            state = call(
                root + "/rebuild?" + urlencode(filters),
                {},
                timeout=int(capacity.get("compute_seconds", 120)) + 30,
            )
    elif args.status:
        state = call(BASE)
    elif args.resume or args.pause:
        from uuid import UUID

        identifier = str(UUID(args.resume or args.pause))
        state = call(f"{BASE}/{identifier}/{'resume' if args.resume else 'pause'}", {})
    else:
        if args.set_number is None:
            parser.error("--set is required for a new collection")
        state = call(
            BASE,
            {
                "set_number": args.set_number,
                "patch": args.patch,
                "target_games": args.target,
                "seed_count": args.seeds,
                "lookback_days": args.days,
                "max_requests": args.max_requests,
            },
        )
    previous = None
    deadline = time.monotonic() + args.wait_seconds
    if not args.rebuild and state is not None:
        poll_url = BASE + "/" + str(state["id"])
    while True:
        rendered = json.dumps(state, ensure_ascii=True, sort_keys=True)
        if rendered != previous:
            print(rendered, flush=True)
            previous = rendered
        if (
            not args.wait
            or state is None
            or state.get("status") not in {"queued", "running"}
        ):
            break
        if time.monotonic() >= deadline:
            print('{"error":"local_wait_timeout","job_unchanged":true}')
            return 2
        time.sleep(5)
        state = call(poll_url)
    return 1 if state is not None and state.get("status") in {"paused", "failed"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
