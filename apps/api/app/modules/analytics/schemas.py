from datetime import datetime

from pydantic import BaseModel

from app.modules.players.schemas import Match, Player


class Metrics(BaseModel):
    match_count: int
    average_placement: float | None
    top_four_rate: float | None
    win_rate: float | None


class PerformanceGroup(Metrics):
    key: str
    label: str


class Frequency(BaseModel):
    name: str
    count: int


class Comparison(BaseModel):
    recent: Metrics
    previous: Metrics
    average_placement_delta: float | None
    top_four_rate_delta: float | None


class Dashboard(BaseModel):
    player: Player
    metrics: Metrics
    matches: list[Match]
    distribution: list[int]
    compositions: list[PerformanceGroup]
    patches: list[PerformanceGroup]
    traits: list[Frequency]
    units: list[Frequency]
    items: list[Frequency]
    comparison: Comparison
    available_patches: list[str]
    available_sets: list[int]
    stored_matches: int
    excluded_matches: int
    synced_at: datetime
    limitations: list[str]
