"""Explicit live Gemini coach check; only demo-luna and an owned fixed question."""

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--knowledge", action="store_true", help="Validate a fixed demo RAG question."
    )
    mode.add_argument(
        "--recent", action="store_true", help="Validate an exact five-game demo review."
    )
    mode.add_argument(
        "--strategy",
        action="store_true",
        help="Validate the curated strategy notes using only the fictional demo.",
    )
    parser.add_argument(
        "--new-attempt",
        action="store_true",
        help="Explicitly submit a fresh question instead of reusing the saved request.",
    )
    args = parser.parse_args()
    parsed = urlsplit(args.api_url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}:
        parser.error("Use the private local API URL.")
    base = args.api_url.rstrip("/")

    def request(path: str, data: dict[str, object] | None = None) -> object:
        req = Request(
            base + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=190) as response:
            return json.load(response)

    state_file = (
        Path(__file__).resolve().parents[1]
        / ".artifacts"
        / (
            "coach-recent-window-demo-check.json"
            if args.recent
            else "coach-strategy-single-demo-check.json"
            if args.strategy
            else "coach-rag-demo-check.json"
            if args.knowledge
            else "coach-demo-check.json"
        )
    )
    path = "/api/players/demo-luna/conversations"
    saved = json.loads(state_file.read_text()) if state_file.exists() else None
    if saved is None:
        request(
            "/api/players/sync",
            {
                "provider": "demo",
                "game_name": "Luna Estratégica",
                "tag_line": "DEMO",
                "limit": 20,
            },
        )
        conversation = request(path, {"filters": {"limit": 20}})
        assert isinstance(conversation, dict)
        saved = {"conversation_id": conversation["id"], "request_id": str(uuid4())}
        state_file.parent.mkdir(exist_ok=True)
        state_file.write_text(json.dumps(saved), encoding="utf-8")
    elif args.new_attempt:
        saved["request_id"] = str(uuid4())
        state_file.write_text(json.dumps(saved), encoding="utf-8")
    result = request(
        f"{path}/{saved['conversation_id']}/messages",
        {
            "request_id": saved["request_id"],
            "message": (
                "Você consegue avaliar as últimas 5 partidas? "
                "Compare os quadros finais sem reconstruir as rodadas."
                if args.recent
                else "Explique slow roll para estudo fora da partida. Consulte a base e cite a fonte."
                if args.strategy
                else "Como posso revisar o quadro final sem inventar decisões por rodada? "
                "Consulte a base de conhecimento e cite os trechos que sustentam a orientação."
                if args.knowledge
                else "Como está meu desempenho nesta amostra? Consulte as métricas "
                "e proponha um exercício de revisão pós-partida."
            ),
        },
    )
    assert isinstance(result, dict)
    print(
        json.dumps(
            {
                "source": "demo",
                "status": result["status"],
                "turn_id": result["id"],
                "error_code": result["error_code"],
                "citations": [
                    source["document_id"] for source in result.get("citations", [])
                ],
                "evidence_status": result["answer"]["evidence_status"]
                if result["answer"]
                else None,
                "tools": [
                    {"name": t["name"], "status": t["status"]}
                    for t in result["tool_executions"]
                ],
                "executions": [
                    {
                        "model": e["actual_model"],
                        "prompt_version": e["prompt_version"],
                        "usage": e["usage"],
                        "latency_ms": e["latency_ms"],
                    }
                    for e in result["executions"]
                ],
            },
            ensure_ascii=False,
        )
    )
    passed = result["status"] == "success"
    if args.recent:
        window = result["answer"].get("match_window") if result["answer"] else None
        passed = (
            passed
            and bool(window)
            and window["complete"]
            and window["analyzed_count"] == 5
        )
        passed = passed and len(result["answer"]["match_observations"]) == 5
        print(json.dumps({"exact_five_game_review": passed, "window": window}))
    if args.strategy:
        passed = (
            passed
            and any(
                source["document_id"] == "slow-roll-and-stabilization"
                for source in result.get("citations", [])
            )
            and not result["answer"]["suggested_exercise"]
        )
        print(json.dumps({"strategy_source_and_no_unsolicited_exercise": passed}))
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except HTTPError as error:
        # API errors are already sanitized; don't emit request bodies/headers or upstream errors.
        print(json.dumps({"status": "http_error", "http_status": error.code}))
        raise SystemExit(1) from None
