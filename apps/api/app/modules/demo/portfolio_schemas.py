"""Reviewed public projections, deliberately excluding private execution/history records."""

from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from app.core.schemas import StrictModel
from app.modules.diagnostics.schemas import DiagnosisQuery
from app.modules.meta.schemas import MetaReferenceNotice, ReferenceSample
from app.modules.players.schemas import Match, Player


class PublishedFinding(StrictModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=700)


class PublishedRecommendation(StrictModel):
    title: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=1, max_length=700)


class PublishedDiagnosis(StrictModel):
    summary: str = Field(min_length=1, max_length=1200)
    strengths: list[PublishedFinding]
    weaknesses: list[PublishedFinding]
    observations: list[PublishedFinding]
    hypotheses: list[PublishedFinding]
    recommendations: list[PublishedRecommendation]
    limitations: list[str]


class PublishedInsight(StrictModel):
    created_at: datetime
    source: Literal["riot"]
    sample_size: int = Field(ge=1, le=50)
    filters: DiagnosisQuery
    diagnosis: PublishedDiagnosis
    meta_reference: MetaReferenceNotice | None = None


class PublishedTurn(StrictModel):
    created_at: datetime
    question: str = Field(min_length=1, max_length=1500)
    answer: str = Field(min_length=1, max_length=3500)
    suggested_exercise: str = Field(max_length=700)
    meta_reference: MetaReferenceNotice | None = None


class PublishedConversation(StrictModel):
    id: str = Field(pattern=r"^example-[12]$")
    title: str = Field(min_length=1, max_length=100)
    filters: DiagnosisQuery
    turns: list[PublishedTurn] = Field(min_length=1, max_length=8)


class PortfolioArchive(StrictModel):
    schema_version: Literal[1] = 1
    exported_at: datetime
    player: Player
    synced_at: datetime
    matches: list[Match] = Field(min_length=1, max_length=200)
    reference: ReferenceSample
    insight: PublishedInsight | None
    conversations: list[PublishedConversation] = Field(min_length=1, max_length=2)

    @model_validator(mode="after")
    def public_scope(self) -> "PortfolioArchive":
        if self.player.id != "portfolio-player" or self.player.source != "riot":
            raise ValueError("Portfolio requires the explicit recorded public profile")
        identifiers = [match.id for match in self.matches]
        if len(set(identifiers)) != len(identifiers) or any(
            not identifier.startswith("recorded-") for identifier in identifiers
        ):
            raise ValueError("Only unique remapped public match identifiers are allowed")
        if len({item.id for item in self.conversations}) != len(self.conversations):
            raise ValueError("Duplicate public examples")
        return self
