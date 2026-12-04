from datetime import datetime

from app.core.schemas import StrictModel
from app.modules.coach.schemas import CoachAnswer
from app.modules.generation.schemas import TokenUsage
from app.modules.knowledge.schemas import KnowledgeHit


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
