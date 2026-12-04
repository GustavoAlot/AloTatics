from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.core.schemas import StrictModel
from app.modules.diagnostics.schemas import DiagnosisQuery
from app.modules.generation.schemas import AIExecution
from app.modules.knowledge.schemas import KnowledgeHit


class CoachAnswer(StrictModel):
    answer: str = Field(min_length=1, max_length=3500)
    evidence_status: Literal["grounded", "insufficient"]
    evidence_ids: list[str] = Field(max_length=4)
    suggested_exercise: str = Field(max_length=700)
    limitations: list[str] = Field(min_length=1, max_length=5)
    source_ids: list[str] = Field(default_factory=list, max_length=5)


class ConversationCreate(StrictModel):
    filters: DiagnosisQuery = Field(default_factory=DiagnosisQuery)


class Conversation(StrictModel):
    id: str
    player_id: str
    source: Literal["demo", "riot"]
    title: str
    filters: DiagnosisQuery
    created_at: datetime
    updated_at: datetime


class CoachMessage(StrictModel):
    request_id: UUID
    message: str = Field(min_length=1, max_length=1500)


class ToolExecution(StrictModel):
    id: str
    name: str
    arguments: dict[str, int | str]
    status: Literal["success", "error"]
    error_code: str | None = None
    latency_ms: int
    result: dict[str, object]


class CoachTurn(StrictModel):
    id: str
    request_id: UUID
    message: str
    status: Literal["running", "success", "failed"]
    created_at: datetime
    answer: CoachAnswer | None = None
    error_code: str | None = None
    error_message: str | None = None
    tool_executions: list[ToolExecution] = Field(default_factory=list)
    executions: list[AIExecution] = Field(default_factory=list)
    history_turns_used: int = 0
    history_turns_omitted: int = 0
    citations: list[KnowledgeHit] = Field(default_factory=list)


class ConversationDetail(StrictModel):
    conversation: Conversation
    turns: list[CoachTurn]
