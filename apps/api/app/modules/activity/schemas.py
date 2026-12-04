from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core.schemas import StrictModel
from app.modules.generation.schemas import TokenUsage


class BudgetUsage(StrictModel):
    limit: int
    reserved: int
    remaining: int
    next_available_at: datetime | None


class ExecutionEntry(StrictModel):
    id: str
    kind: Literal["generation", "embedding"]
    purpose: str
    model: str
    actual_model: str | None = None
    prompt_version: str | None = None
    status: str
    error_code: str | None
    created_at: datetime
    latency_ms: int
    usage: TokenUsage
    context_chars: int | None = None
    dimensions: int | None = None


class TurnTrace(StrictModel):
    id: str
    created_at: datetime
    status: str
    model_calls: int
    tools: list[str]
    failed_tools: int
    retrieved_chunks: int
    cited_sources: int
    error_code: str | None


class EvaluationCase(StrictModel):
    id: str = Field(max_length=100)
    passed: bool


class EvaluationSuite(StrictModel):
    name: str
    mode: str
    passed: int
    total: int
    cases: list[EvaluationCase]
    limitation: str


class EvaluationRun(StrictModel):
    id: str
    created_at: datetime
    suites: list[EvaluationSuite]


class LabState(StrictModel):
    generation_budget: BudgetUsage
    session_budget: BudgetUsage
    embedding_budget: BudgetUsage
    executions: list[ExecutionEntry]
    total_executions: int
    turns: list[TurnTrace]
    evaluation: EvaluationRun | None
