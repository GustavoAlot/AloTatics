"""Conservative explicit recent-window intent and independently checked answer coverage."""

import re
import unicodedata
from typing import TYPE_CHECKING

from pydantic import Field

from app.core.errors import AppError
from app.core.schemas import StrictModel
from app.modules.analytics.recent import RECENT_MATCH_LIMIT, RecentMatchBatch
from app.modules.analytics.schemas import Metrics

if TYPE_CHECKING:
    from app.modules.coach.schemas import CoachAnswer, CoachTurn


class MatchWindowRequest(StrictModel):
    requested_count: int = Field(ge=1, le=999)
    limit: int = Field(ge=1, le=RECENT_MATCH_LIMIT)


class AnswerMatchWindow(StrictModel):
    requested_count: int
    analyzed_count: int
    complete: bool
    metrics: Metrics
    placements: list[int]
    levels: list[int]


class MatchObservation(StrictModel):
    recent_index: int = Field(ge=1, le=RECENT_MATCH_LIMIT)
    observation: str = Field(min_length=1, max_length=200)


def requested_window(question: str, conversation_limit: int) -> MatchWindowRequest | None:
    text = "".join(
        c
        for c in unicodedata.normalize("NFKD", question.casefold())
        if not unicodedata.combining(c)
    )
    words = {
        "um": 1,
        "dois": 2,
        "uma": 1,
        "duas": 2,
        "tres": 3,
        "quatro": 4,
        "cinco": 5,
        "seis": 6,
        "sete": 7,
        "oito": 8,
        "nove": 9,
        "dez": 10,
    }
    number = r"(?:\d{1,3}|" + "|".join(words) + r")"
    patterns = [
        rf"\bultim[oa]s?\s+({number})\s+(?:partidas?|jogos?)\b",
        rf"\b({number})\s+ultim[oa]s?\s+(?:partidas?|jogos?)\b",
        rf"\b({number})\s+(?:partidas?|jogos?)\s+(?:mais\s+)?recentes\b",
    ]
    counts = set()
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            preceding = text[max(0, match.start() - 45) : match.start()]
            if re.search(r"\b(?:nao|sem|ignore)\b[^.!?]*$", preceding):
                return None
            raw = match.group(1)
            counts.add(words[raw] if raw in words else int(raw))
    if len(counts) != 1 or next(iter(counts)) < 1:
        return None
    count = counts.pop()
    return MatchWindowRequest(
        requested_count=count, limit=min(count, RECENT_MATCH_LIMIT, conversation_limit)
    )


def answer_window(turn: "CoachTurn", answer: "CoachAnswer") -> AnswerMatchWindow | None:
    request = turn.match_request
    if request is None and not answer.match_observations:
        # Reading a batch need not create an unsolicited report in a conversational reply.
        return None
    candidates = [
        tool
        for tool in turn.tool_executions
        if tool.name == "get_recent_matches"
        and tool.status == "success"
        and tool.id in answer.evidence_ids
        and (request is None or tool.arguments.get("count") == request.limit)
    ]
    if not candidates:
        if request or answer.match_observations:
            raise AppError(
                502,
                "coach_window_not_covered",
                "O Coach não analisou o conjunto de partidas solicitado. Tente um novo envio.",
            )
        return None
    batch = RecentMatchBatch.model_validate(candidates[-1].result["data"])
    expected = set(range(1, batch.analyzed_count + 1))
    actual = [item.recent_index for item in answer.match_observations]
    if len(actual) != len(expected) or set(actual) != expected:
        raise AppError(
            502,
            "coach_window_not_covered",
            "A resposta não apresentou uma observação para cada partida analisada.",
        )
    requested = request.requested_count if request else batch.requested_count
    complete = batch.analyzed_count == requested
    if not complete and answer.evidence_status == "grounded":
        raise AppError(
            502,
            "coach_window_not_covered",
            "A resposta não reconheceu que faltam partidas no recorte solicitado.",
        )
    return AnswerMatchWindow(
        requested_count=requested,
        analyzed_count=batch.analyzed_count,
        complete=complete,
        metrics=batch.metrics,
        placements=[match.placement for match in batch.matches],
        levels=[match.level for match in batch.matches],
    )
