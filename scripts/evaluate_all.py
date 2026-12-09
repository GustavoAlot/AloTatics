"""Run offline suites and optionally persist their ACTUAL summaries in the local AI Lab."""

import argparse
import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import Settings
from app.infrastructure.database import Database, migrate
from app.modules.activity.repository import LabRepository
from app.modules.activity.schemas import EvaluationCase, EvaluationRun, EvaluationSuite

from scripts.eval_coach import evaluate as coach_evaluate
from scripts.eval_guardrails import evaluate as guards_evaluate
from scripts.eval_retrieval import evaluate as retrieval_evaluate


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save summaries to the local development database",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    suites = []
    for name, runner in [
        ("coach-and-window-v1", coach_evaluate),
        ("retrieval-resilience-v1", retrieval_evaluate),
        ("guardrails-v1", guards_evaluate),
    ]:
        result = await runner()
        suites.append(
            EvaluationSuite(
                name=name,
                mode=result["mode"],
                passed=result["passed"],
                total=result["total"],
                cases=[
                    EvaluationCase(id=case["id"], passed=case["passed"])
                    for case in result["results"]
                ],
                limitation=result["limitations"],
            )
        )
    run = EvaluationRun(id=str(uuid4()), created_at=datetime.now(UTC), suites=suites)
    if args.save:
        config = Settings()
        if config.app_env == "production":
            parser.error("Do not write evaluation activity into a public demo database")
        db = Database(config.resolved_database_url)
        try:
            migrate(db.engine)
            LabRepository(db).save_evaluation(run)
        finally:
            db.close()
    rendered = run.model_dump_json(indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)
    return 0 if all(suite.passed == suite.total for suite in suites) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
