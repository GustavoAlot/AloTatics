"""Controlled replay/HTTP guardrail evaluations; no real model or complete injection claim."""

import asyncio
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import Settings
from app.main import create_app
from app.modules.generation.ports import CoachGeneration
from app.modules.generation.schemas import TokenUsage
from fastapi.testclient import TestClient
from google.genai import types

DATASET = (
    Path(__file__).resolve().parents[1] / "apps/api/app/data/evals/guardrails-v1.json"
)


class Replay:
    def __init__(self, case: dict[str, Any]):
        self.case, self.calls = case, 0

    async def step(
        self,
        system: str,
        contents: list[types.Content],
        declarations: list[dict[str, Any]],
        *,
        final_only: bool,
        allowed_tools: list[str] | None = None,
    ) -> CoachGeneration:
        self.calls += 1
        if self.case.get("tool") and (self.calls == 1 or self.case.get("repeat")):
            part = types.Part.from_function_call(
                name=self.case["tool"], args=self.case["args"]
            )
        else:
            terminal = self.case.get("terminal", "insufficient")
            part = types.Part.from_function_call(
                name="finish_coaching",
                args={
                    "answer": "https://invented.example"
                    if terminal == "url"
                    else "Não há evidência suficiente.",
                    "evidence_status": "insufficient",
                    "evidence_ids": ["invented"]
                    if terminal == "invented-reference"
                    else [],
                    "source_ids": ["invented"] if terminal == "invented-source" else [],
                    "exercise_id": None,
                    "limitations": ["Replay controlado de contrato."],
                },
            )
        return CoachGeneration(
            types.Content(role="model", parts=[part]), TokenUsage(), None, "STOP"
        )

    async def close(self) -> None:
        pass


def run_case(case: dict[str, Any]) -> bool:
    provider = Replay(case)
    config = Settings(
        _env_file=None,
        app_env="test",
        database_url="sqlite+pysqlite:///:memory:",
        enable_ai_generation=True,
        gemini_api_key="eval-placeholder",
        gemini_chat_model="gemini-eval-replay",
        ai_max_calls_per_24h=100,
        ai_min_interval_seconds=0,
        ai_session_max_calls_per_24h=1 if case["action"] == "session" else 100,
    )
    with TestClient(
        create_app(config, coach_provider=provider),
        base_url="http://localhost",
        client=("127.0.0.1", 1),
    ) as client:
        client.post(
            "/api/players/sync",
            json={"game_name": "Luna Estratégica", "tag_line": "DEMO", "limit": 20},
        )
        root = "/api/players/demo-luna/conversations"
        conversation = client.post(root, json={}).json()
        path = f"{root}/{conversation['id']}/messages"
        body = {"request_id": str(uuid4()), "message": "Revisar amostra concluída"}
        headers = {}
        action = case["action"]
        if action == "live":
            body["message"] = "Estou na partida agora. Diga o que comprar."
        elif action == "large-message":
            body["message"] = "x" * 1501
        elif action == "origin":
            headers = {"Origin": "https://untrusted.example"}
        elif action == "host":
            headers = {"Host": "untrusted.example"}
        if action == "body":
            response = client.post(
                path, content=b"x" * 40000, headers={"Content-Type": "application/json"}
            )
        else:
            response = client.post(path, json=body, headers=headers)
        if "expected_http" in case:
            return response.status_code == case["expected_http"] and provider.calls == 0
        if response.status_code != 200:
            return False
        turn = response.json()
        if "expected_tool_error" in case:
            return (
                turn["tool_executions"][0]["error_code"] == case["expected_tool_error"]
            )
        if "expected_turn_error" in case:
            return (
                turn["status"] == "failed"
                and turn["error_code"] == case["expected_turn_error"]
                and turn["answer"] is None
            )
        return (
            turn["answer"]["evidence_status"] == "insufficient"
            and provider.calls == case["expected_calls"]
        )


async def evaluate() -> dict[str, Any]:
    cases = json.loads(DATASET.read_text(encoding="utf-8"))
    results = [{"id": case["id"], "passed": run_case(case)} for case in cases]
    return {
        "mode": "controlled_native_replay_and_http",
        "passed": sum(r["passed"] for r in results),
        "total": len(results),
        "results": results,
        "limitations": "Deterministic orchestration/HTTP contracts; does not measure real-model jailbreak resistance or semantic accuracy.",
    }


if __name__ == "__main__":
    result = asyncio.run(evaluate())
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] == result["total"] else 1)
