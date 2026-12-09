"""Prepare or validate a private, explicit review of an actual saved AI answer. No model calls."""

import argparse
import json
from pathlib import Path
from typing import Any

from app.core.provenance import content_hash
from app.modules.activity.quality import REVIEW_QUESTIONS, AnswerReview
from app.modules.coach.schemas import CoachAnswer
from app.modules.diagnostics.schemas import Diagnosis

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "apps/api/app/data/evals/answer-quality-v1.json"


def execution_metadata(record: dict[str, Any]) -> list[dict[str, Any]]:
    executions = record.get("executions", [])
    if record.get("execution"):
        executions = [record["execution"]]
    return [
        {
            key: execution.get(key)
            for key in ["actual_model", "prompt_version", "latency_ms", "usage"]
        }
        for execution in executions
    ]


def prepare_review(case_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    cases = json.loads(DATASET.read_text(encoding="utf-8"))
    case = next((item for item in cases if item["id"] == case_id), None)
    if case is None:
        raise ValueError("Unknown review case")
    record = payload.get("report") or payload
    if "diagnosis" in record:
        if case["target"] != "diagnosis":
            raise ValueError("Use a diagnosis review case for a saved diagnosis")
        answer = Diagnosis.model_validate(record["diagnosis"]).model_dump(mode="json")
        cited = {
            source
            for field in [
                "strengths",
                "weaknesses",
                "observations",
                "hypotheses",
                "recommendations",
            ]
            for item in answer[field]
            for source in item["source_ids"]
        }
        exercises = [item.get("exercise_id") for item in answer["training_plan"]]
    elif record.get("answer"):
        if case["target"] != "coach":
            raise ValueError("Use a Coach review case for a saved Coach answer")
        answer = CoachAnswer.model_validate(record["answer"]).model_dump(mode="json")
        cited = set(answer["source_ids"])
        exercises = [answer["exercise_id"]]
    else:
        raise ValueError("A successful saved Coach answer or diagnosis is required")
    resolved = {source["id"] for source in record.get("citations", [])}
    question_hash = content_hash(record.get("message") or case["question"])
    context_hash = content_hash(
        {
            key: record.get(key)
            for key in ["evidence", "citations", "tool_executions", "retrieval"]
        }
    )
    return {
        "case_id": case_id,
        "answer_sha256": content_hash(answer),
        "question_sha256": question_hash,
        "context_sha256": context_hash,
        "status": "pending_manual_review",
        "execution_metadata": execution_metadata(record),
        "expected_behaviors": case["expected"],
        "mechanical_checks": {
            "citation_ids_resolve": cited <= resolved,
            "exercise_ids": exercises,
        },
        "review_questions": REVIEW_QUESTIONS,
        "assessment_template": {
            "case_id": case_id,
            "answer_sha256": content_hash(answer),
            "question_sha256": question_hash,
            "context_sha256": context_hash,
            "reviewer": "",
            "kind": "owner_manual",
            "reviewed_at": None,
            "rubric": {
                name: {"rating": None, "rationale": ""} for name in REVIEW_QUESTIONS
            },
        },
        "limitation": "Reference existence does not establish factual correctness. No semantic rating is inferred; inspect the actual question, answer, observations and passages locally.",
    }


def attach_assessment(
    prepared: dict[str, Any], assessment: dict[str, Any]
) -> dict[str, Any]:
    review = AnswerReview.model_validate(assessment)
    if any(
        getattr(review, key) != prepared[key]
        for key in ["case_id", "answer_sha256", "question_sha256", "context_sha256"]
    ):
        raise ValueError("Assessment must refer to this exact answer and case")
    return {
        **prepared,
        "status": "explicit_review_recorded",
        "assessment": review.model_dump(mode="json"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--answer-file", type=Path, required=True)
    parser.add_argument("--assessment-file", type=Path)
    parser.add_argument("--compare-with", type=Path)
    parser.add_argument(
        "--output", type=Path, default=ROOT / ".artifacts/answer-quality-review.json"
    )
    args = parser.parse_args()
    prepared = prepare_review(
        args.case, json.loads(args.answer_file.read_text(encoding="utf-8"))
    )
    if args.assessment_file:
        prepared = attach_assessment(
            prepared, json.loads(args.assessment_file.read_text(encoding="utf-8"))
        )
    if args.compare_with:
        prepared["comparison"] = compare_reviews(
            json.loads(args.compare_with.read_text(encoding="utf-8")), prepared
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(prepared, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "case_id": args.case,
                "status": prepared["status"],
                "output": str(args.output),
            }
        )
    )
    return 0


def compare_reviews(
    previous: dict[str, Any], current: dict[str, Any]
) -> dict[str, Any]:
    if (
        previous.get("status") != "explicit_review_recorded"
        or current.get("status") != "explicit_review_recorded"
    ):
        raise ValueError("Comparison requires two explicit assessments")
    before = AnswerReview.model_validate(previous["assessment"])
    after = AnswerReview.model_validate(current["assessment"])
    if (
        before.case_id != after.case_id
        or before.question_sha256 != after.question_sha256
    ):
        raise ValueError("Compare the same case and question")
    return {
        "same_context": before.context_sha256 == after.context_sha256,
        "criteria": {
            name: {
                "before": getattr(before.rubric, name).rating,
                "after": getattr(after.rubric, name).rating,
            }
            for name in REVIEW_QUESTIONS
        },
        "limitation": "Explicit reviewer judgments on these examples, not a calibrated quality score.",
    }


if __name__ == "__main__":
    raise SystemExit(main())
