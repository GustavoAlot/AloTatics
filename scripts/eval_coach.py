"""Credential-free replay evaluation of coach orchestration; NOT model quality scoring."""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import Settings
from app.main import create_app
from app.modules.coach.schemas import CoachMessage, ConversationCreate
from app.modules.generation.ports import CoachGeneration
from app.modules.generation.schemas import TokenUsage
from app.modules.players.schemas import SyncRequest
from google.genai import types


class ReplayProvider:
    """Predetermined native calls, used ONLY by this isolated evaluation process."""

    def __init__(self) -> None:
        self.case: dict[str, Any] = {}
        self.calls = 0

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
        if self.calls == 1 or self.case.get("repeat"):
            parts = [
                types.Part.from_function_call(name=call["name"], args=call["args"])
                for call in self.case["calls"]
            ]
        else:
            grounded = self.case["answer_status"] == "grounded"
            parts = [
                types.Part.from_function_call(
                    name="finish_coaching",
                    args={
                        "answer": "Replay de avaliação; consulte os resultados determinísticos registrados.",
                        "evidence_status": self.case["answer_status"],
                        "evidence_ids": self.case.get(
                            "references", ["tool.1"] if grounded else []
                        ),
                        "exercise_id": None,
                        "match_observations": [
                            {
                                "recent_index": i,
                                "observation": "Observação controlada de avaliação.",
                            }
                            for i in range(1, self.case.get("review_count", 0) + 1)
                        ],
                        "limitations": [
                            "Replay não mede a qualidade de um modelo real."
                        ],
                    },
                )
            ]
        return CoachGeneration(
            types.Content(role="model", parts=parts), TokenUsage(), None, "STOP"
        )

    async def close(self) -> None:
        pass


async def evaluate() -> dict[str, object]:
    dataset = (
        Path(__file__).resolve().parents[1] / "apps/api/app/data/evals/coach-v1.json"
    )
    cases = json.loads(dataset.read_text(encoding="utf-8"))
    cases += json.loads(
        (dataset.parent / "coach-window-v1.json").read_text(encoding="utf-8")
    )
    provider = ReplayProvider()
    application = create_app(
        Settings(
            _env_file=None,
            app_env="test",
            database_url="sqlite+pysqlite:///:memory:",
            enable_ai_generation=True,
            gemini_api_key="eval-placeholder",
            gemini_chat_model="gemini-eval-replay",
            ai_min_interval_seconds=0,
            ai_max_calls_per_24h=100,
        ),
        coach_provider=provider,
    )
    results = []
    async with application.router.lifespan_context(application):
        await application.state.sync_service.sync(
            SyncRequest(
                provider="demo",
                game_name="Luna Estratégica",
                tag_line="DEMO",
                limit=20,
            )
        )
        service = application.state.coach_service
        for case in cases:
            provider.case, provider.calls = case, 0
            conversation = service.create("demo-luna", ConversationCreate())
            turn = await service.send(
                "demo-luna",
                conversation.id,
                CoachMessage(
                    request_id=uuid4(),
                    message=case["question"],
                ),
            )
            checks = [turn.status == case["expected_status"]]
            if "expected_error" in case:
                checks.append(turn.error_code == case["expected_error"])
            if "expected_model_calls" in case:
                checks.append(provider.calls == case["expected_model_calls"])
            if "expected_tool_error" in case:
                checks.append(
                    turn.tool_executions[0].error_code == case["expected_tool_error"]
                )
            if "answer_status" in case and turn.status == "success":
                checks.append(
                    turn.answer is not None
                    and turn.answer.evidence_status == case["answer_status"]
                )
            if "expected_window_count" in case:
                window = turn.answer.match_window if turn.answer else None
                checks.append(
                    window is not None
                    and window.analyzed_count == case["expected_window_count"]
                )
                checks.append(
                    window is not None
                    and window.requested_count == case["expected_requested_count"]
                )
            data = (
                turn.tool_executions[0].result.get("data", {})
                if turn.tool_executions
                else {}
            )
            for key, expected in case.get("data_checks", {}).items():
                value: Any = data
                for segment in key.split("."):
                    value = value.get(segment) if isinstance(value, dict) else None
                checks.append(value == expected)
            if "expected_group_count" in case:
                checks.append(
                    isinstance(data, dict)
                    and len(data["groups"]) == case["expected_group_count"]
                )
            results.append(
                {
                    "id": case["id"],
                    "passed": all(checks),
                    "checks": len(checks),
                    "model_calls_replayed": provider.calls,
                }
            )
    return {
        "mode": "offline_native_call_replay",
        "dataset": ["coach-v1", "coach-window-v1"],
        "passed": sum(r["passed"] for r in results),
        "total": len(results),
        "results": results,
        "limitations": "Checks orchestration/contracts, not real-model selection or factual accuracy.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = asyncio.run(evaluate())
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)
    raise SystemExit(0 if result["passed"] == result["total"] else 1)
