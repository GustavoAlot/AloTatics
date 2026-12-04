import re

from pydantic import ValidationError

from app.core.errors import AppError
from app.modules.diagnostics.schemas import (
    Confidence,
    Diagnosis,
    Evidence,
    Finding,
    Recommendation,
    TrainingTask,
)


def validate_diagnosis(text: str, evidence: list[Evidence]) -> Diagnosis:
    if len(text) > 45000:
        raise AppError(502, "ai_invalid_output", "O modelo retornou um diagnóstico grande demais.")
    try:
        diagnosis = Diagnosis.model_validate_json(text)
    except ValidationError:
        raise AppError(
            502,
            "ai_invalid_output",
            "O modelo retornou um formato inválido. Nenhum diagnóstico parcial foi publicado.",
        ) from None
    if re.search(r"https?://|www\.", diagnosis.model_dump_json(), flags=re.IGNORECASE):
        raise AppError(
            502, "ai_invalid_evidence", "O modelo tentou incluir uma fonte externa não verificada."
        )
    catalog = {item.id: item for item in evidence}
    findings: list[Finding] = [
        *diagnosis.strengths,
        *diagnosis.weaknesses,
        *diagnosis.observations,
        *diagnosis.hypotheses,
    ]
    referenced: list[Finding | Recommendation | TrainingTask] = [
        *findings,
        *diagnosis.recommendations,
        *diagnosis.training_plan,
    ]
    for item in referenced:
        if any(reference not in catalog for reference in item.evidence_ids):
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
    return diagnosis
