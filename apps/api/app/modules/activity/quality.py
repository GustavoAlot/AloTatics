"""Explicit answer-review records, separate from mechanical contract evaluations."""

from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core.schemas import StrictModel

Rating = Literal["pass", "partial", "fail", "not_applicable"]


class CriterionReview(StrictModel):
    rating: Rating
    rationale: str = Field(min_length=10, max_length=1200)


class AnswerRubric(StrictModel):
    relevance: CriterionReview
    grounding: CriterionReview
    specificity: CriterionReview
    actionability: CriterionReview
    uncertainty: CriterionReview


class AnswerReview(StrictModel):
    case_id: str = Field(pattern=r"^[a-z0-9-]{1,80}$")
    answer_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    question_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    context_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    reviewer: str = Field(min_length=1, max_length=80)
    kind: Literal["owner_manual", "agent_manual"]
    reviewed_at: datetime
    rubric: AnswerRubric


REVIEW_QUESTIONS = {
    "relevance": "A resposta atende à pergunta sem desviar para conselhos genéricos?",
    "grounding": (
        "Cada fato pessoal e orientação atribuída corresponde aos dados ou trechos fornecidos?"
    ),
    "specificity": "Explica o motivo e uma condição ou exceção relevante, sem inventar detalhes?",
    "actionability": (
        "A tarefa, se solicitada, é útil e executável com os dados que o produto mostra?"
    ),
    "uncertainty": (
        "Separa fatos, recomendações e informações ausentes; respeita amostras e versões?"
    ),
}
