from datetime import datetime

from app.schemas.coach import CoachAnswer
from app.schemas.diagnosis import StrictModel, TokenUsage
from app.schemas.knowledge import KnowledgeHit


class RecordedCall(StrictModel):
    model: str
    prompt_version: str
    latency_ms: int
    usage: TokenUsage


class RecordedExample(StrictModel):
    recorded_at: datetime
    label: str
    question: str
    answer: CoachAnswer
    citations: list[KnowledgeHit]
    calls: list[RecordedCall]
