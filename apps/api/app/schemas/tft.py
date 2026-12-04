from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Source = Literal["demo", "riot"]


class Player(BaseModel):
    id: str
    game_name: str
    tag_line: str
    region: Literal["BR1"] = "BR1"
    source: Source
    rank: str | None = None


class ResolvedPlayer(BaseModel):
    profile: Player
    puuid: str = Field(repr=False)


class Trait(BaseModel):
    name: str
    num_units: int = Field(ge=0)
    tier_current: int = Field(ge=0)
    style: int = Field(default=0, ge=0)


class Unit(BaseModel):
    character_id: str
    tier: int = Field(ge=1, le=4)
    rarity: int | None = None
    item_ids: list[int] = Field(default_factory=list)
    item_names: list[str] = Field(default_factory=list)


class Match(BaseModel):
    id: str
    played_at: datetime
    patch: str
    game_version: str
    set_number: int = Field(ge=1)
    queue_id: int
    game_type: str | None = None
    placement: int = Field(ge=1, le=32)
    level: int = Field(ge=1, le=20)
    duration_seconds: float = Field(ge=0)
    survival_seconds: float | None = Field(default=None, ge=0)
    units: list[Unit]
    traits: list[Trait]


class SyncRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    provider: Source = "demo"
    game_name: str = Field(min_length=1, max_length=64)
    tag_line: str = Field(min_length=1, max_length=16)
    region: Literal["BR1"] = "BR1"
    limit: Literal[10, 20, 50] = 20

    @field_validator("game_name", "tag_line")
    @classmethod
    def reject_control_characters(cls, value: str) -> str:
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Control characters are not allowed")
        return value


class SyncResult(BaseModel):
    player: Player
    new_matches: int
    total_matches: int
    cached: bool
    synced_at: datetime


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
