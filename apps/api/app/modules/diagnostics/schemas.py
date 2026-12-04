from datetime import datetime
from typing import Literal

from pydantic import Field, JsonValue

from app.core.schemas import StrictModel
from app.modules.generation.schemas import AICapability, AIExecution

Confidence = Literal["limited", "moderate", "strong"]


class DiagnosisQuery(StrictModel):
    limit: Literal[10, 20, 50] = 20
    patch: str | None = Field(default=None, max_length=100)
    set_number: int | None = Field(default=None, ge=1)
    queue_id: Literal[1090, 1100] = 1100
    refresh: bool = False


class Finding(StrictModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=700)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)
    confidence: Confidence


class Hypothesis(Finding):
    confidence: Literal["limited"]


class Recommendation(StrictModel):
    title: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=1, max_length=700)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)


class TrainingTask(StrictModel):
    focus: str = Field(min_length=1, max_length=100)
    exercise: str = Field(min_length=1, max_length=700)
    success_criterion: str = Field(min_length=1, max_length=300)
    duration_minutes: int = Field(ge=5, le=60)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)


class Diagnosis(StrictModel):
    summary: str = Field(min_length=1, max_length=1200)
    strengths: list[Finding] = Field(max_length=3)
    weaknesses: list[Finding] = Field(max_length=3)
    observations: list[Finding] = Field(max_length=4)
    hypotheses: list[Hypothesis] = Field(max_length=3)
    recommendations: list[Recommendation] = Field(min_length=1, max_length=4)
    training_plan: list[TrainingTask] = Field(min_length=1, max_length=3)
    limitations: list[str] = Field(min_length=1, max_length=8)


class Evidence(StrictModel):
    id: str
    label: str
    data: dict[str, JsonValue]
    match_count: int


class DiagnosisReport(StrictModel):
    id: str
    player_id: str
    source: Literal["demo", "riot"]
    created_at: datetime
    sample_size: int
    filters: DiagnosisQuery
    diagnosis: Diagnosis
    evidence: list[Evidence]
    execution: AIExecution
    limitations: list[str]


class DiagnosisState(StrictModel):
    capability: AICapability
    report: DiagnosisReport | None
    stale: bool = False
    cached: bool = False
    latest_execution: AIExecution | None = None
