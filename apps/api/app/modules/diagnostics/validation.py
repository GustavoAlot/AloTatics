import re

from pydantic import ValidationError

from app.core.errors import AppError
from app.modules.analytics.study import StudyExercise, choose_exercise
from app.modules.diagnostics.schemas import (
    Confidence,
    Diagnosis,
    DiagnosisDraft,
    Evidence,
    Finding,
    Recommendation,
    TrainingTask,
)
from app.modules.knowledge.schemas import KnowledgeHit


def validate_diagnosis(
    text: str,
    evidence: list[Evidence],
    exercises: list[StudyExercise] | None = None,
    sources: list[KnowledgeHit] | None = None,
) -> Diagnosis:
    if len(text) > 45000:
        raise AppError(502, "ai_invalid_output", "O modelo retornou um diagnóstico grande demais.")
    try:
        draft = DiagnosisDraft.model_validate_json(text)
    except ValidationError:
        raise AppError(
            502,
            "ai_invalid_output",
            "O modelo retornou um formato inválido. Nenhum diagnóstico parcial foi publicado.",
        ) from None
    if re.search(r"https?://|www\.", draft.model_dump_json(), flags=re.IGNORECASE):
        raise AppError(
            502, "ai_invalid_evidence", "O modelo tentou incluir uma fonte externa não verificada."
        )
    catalog = {item.id: item for item in evidence}
    findings: list[Finding] = [
        *draft.strengths,
        *draft.weaknesses,
        *draft.observations,
        *draft.hypotheses,
    ]
    referenced: list[Finding | Recommendation] = [
        *findings,
        *draft.recommendations,
    ]
    source_ids = {source.id for source in sources or []}
    for item in referenced:
        if any(reference not in catalog for reference in item.evidence_ids) or any(
            source_id not in source_ids for source_id in item.source_ids
        ):
            raise AppError(
                502,
                "ai_invalid_evidence",
                "O modelo citou evidências que não foram fornecidas. "
                "Nenhuma análise foi publicada.",
            )
        item.evidence_ids = list(dict.fromkeys(item.evidence_ids))
    # Evidence strength is a conservative sample-size heuristic, never a probability.
    levels = {"limited": 0, "moderate": 1, "strong": 2}
    names: list[Confidence] = ["limited", "moderate", "strong"]
    for finding in findings:
        sample = min(catalog[reference].match_count for reference in finding.evidence_ids)
        ceiling = 0 if sample < 5 else 1 if sample < 20 else 2
        finding.confidence = names[min(levels[finding.confidence], ceiling)]
    tasks = [
        TrainingTask(
            **choose_exercise(choice, exercises or []).model_dump(), evidence_ids=["sample"]
        )
        for choice in dict.fromkeys(item.exercise_id for item in draft.training_plan)
    ]
    return Diagnosis(**draft.model_dump(exclude={"training_plan"}), training_plan=tasks)
