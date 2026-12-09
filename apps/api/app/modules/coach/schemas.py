from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.core.schemas import StrictModel
from app.modules.analytics.study import ExerciseId
from app.modules.coach.claims import MetaNumericClaim
from app.modules.coach.window import AnswerMatchWindow, MatchObservation, MatchWindowRequest
from app.modules.diagnostics.schemas import DiagnosisQuery
from app.modules.generation.schemas import AIExecution
from app.modules.knowledge.schemas import KnowledgeHit
from app.modules.meta.schemas import MetaReferenceNotice


class CoachAnswer(StrictModel):
    answer_origin: Literal["model", "verified_reference"] = "model"
    numeric_claims: list[MetaNumericClaim] = Field(default_factory=list, max_length=24)
    answer: str = Field(min_length=1, max_length=3500)
    evidence_status: Literal["grounded", "insufficient"]
    evidence_ids: list[str] = Field(max_length=4)
    suggested_exercise: str = Field(max_length=700)
    limitations: list[str] = Field(min_length=1, max_length=5)
    source_ids: list[str] = Field(default_factory=list, max_length=5)
    exercise_id: ExerciseId | None = None
    match_window: AnswerMatchWindow | None = None
    match_observations: list[MatchObservation] = Field(default_factory=list, max_length=10)
    meta_reference: MetaReferenceNotice | None = None


class CoachAnswerDraft(StrictModel):
    numeric_claims: list[MetaNumericClaim] = Field(
        default_factory=list,
        max_length=24,
        description="Legacy input only; current numbers use server-rendered fact references.",
    )
    answer: str = Field(min_length=1, max_length=3500)
    evidence_status: Literal["grounded", "insufficient"]
    evidence_ids: list[str] = Field(
        max_length=4,
        description="IDs tool.N das consultas válidas deste turno; não são IDs de trechos.",
    )
    exercise_id: ExerciseId | None = None
    limitations: list[str] = Field(min_length=1, max_length=5)
    source_ids: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="IDs hits[].id de trechos recuperados neste turno; nunca tool.N ou URLs.",
    )
    match_observations: list[MatchObservation] = Field(
        default_factory=list,
        max_length=10,
        description="Notas por partida apenas quando essa revisão foi pedida. "
        "Pergunta geral ou continuação: deixe vazio, mesmo consultando um lote.",
    )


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
    source_snapshot_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    id: str
    name: str
    arguments: dict[str, int | str]
    status: Literal["success", "error"]
    error_code: str | None = None
    latency_ms: int
    result: dict[str, object]


class CoachTurn(StrictModel):
    numeric_fallback_reason: (
        Literal["coach_invalid_numeric_claim", "coach_invalid_numeric_reference"] | None
    ) = None
    id: str
    request_id: UUID
    message: str
    status: Literal["running", "success", "failed"]
    created_at: datetime
    answer: CoachAnswer | None = None
    error_code: str | None = None
    error_message: str | None = None
    retry_at: datetime | None = None
    match_request: MatchWindowRequest | None = None
    tool_executions: list[ToolExecution] = Field(default_factory=list)
    executions: list[AIExecution] = Field(default_factory=list)
    history_turns_used: int = 0
    history_turns_omitted: int = 0
    citations: list[KnowledgeHit] = Field(default_factory=list)


class ConversationDetail(StrictModel):
    conversation: Conversation
    turns: list[CoachTurn]
