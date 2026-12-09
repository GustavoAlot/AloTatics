from datetime import datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from app.core.schemas import StrictModel

Source = Literal["demo", "riot"]


class CharacterResolution(StrictModel):
    requested: str
    status: Literal["exact_id", "resolved_name", "not_found", "ambiguous"]
    character_id: str | None = None
    candidate_ids: list[str] = Field(default_factory=list, max_length=5)
    more_candidates: bool = False


class Player(BaseModel):
    id: str
    game_name: str
    tag_line: str
    region: Literal["BR1"] = "BR1"
    source: Source
    rank: str | None = None


class RankObservation(StrictModel):
    observed_at: datetime
    label: str = Field(min_length=1, max_length=100)
    tier: str | None = None
    division: str | None = None
    league_points: int | None = Field(default=None, ge=0)


class ResolvedPlayer(BaseModel):
    profile: Player
    puuid: str = Field(repr=False)
    rank_observation: RankObservation | None = None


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


class FinalStats(StrictModel):
    gold_left: int | None = Field(default=None, ge=0, strict=True)
    last_round: int | None = Field(default=None, ge=0, strict=True)
    players_eliminated: int | None = Field(default=None, ge=0, strict=True)
    damage_to_players: int | None = Field(default=None, ge=0, strict=True)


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
    final_stats: FinalStats | None = None

    @model_serializer(mode="wrap")
    def preserve_legacy_snapshot(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        # Old immutable snapshots/hashes must not gain a synthetic null-valued key.
        result: dict[str, Any] = handler(self)
        if self.final_stats is None:
            result.pop("final_stats", None)
        return result


class AnonymousBoard(StrictModel):
    placement: int = Field(ge=1, le=8)
    level: int = Field(ge=1, le=20)
    survival_seconds: float | None = Field(default=None, ge=0)
    units: list[Unit]
    traits: list[Trait]
    final_stats: FinalStats | None = None


class AnonymousLobby(StrictModel):
    played_at: datetime
    patch: str
    game_version: str
    set_number: int = Field(ge=1)
    queue_id: Literal[1090, 1100]
    duration_seconds: float = Field(ge=0)
    boards: list[AnonymousBoard] = Field(min_length=8, max_length=8)

    @model_validator(mode="after")
    def validate_positions(self) -> "AnonymousLobby":
        if {board.placement for board in self.boards} != set(range(1, 9)):
            raise ValueError("A standard lobby requires eight unique final placements")
        return self


class MatchAcquisition(StrictModel):
    match: Match
    lobby: AnonymousLobby | None = None

    @model_validator(mode="after")
    def verify_selected_board(self) -> "MatchAcquisition":
        if self.lobby is not None:
            for field in (
                "played_at",
                "patch",
                "game_version",
                "set_number",
                "queue_id",
                "duration_seconds",
            ):
                if getattr(self.match, field) != getattr(self.lobby, field):
                    raise ValueError("Lobby and selected snapshot must describe the same game")
            board = next(
                (b for b in self.lobby.boards if b.placement == self.match.placement), None
            )
            if board is None or any(
                getattr(board, field) != getattr(self.match, field)
                for field in ("level", "survival_seconds", "units", "traits", "final_stats")
            ):
                raise ValueError("Selected board must agree with its lobby observation")
        return self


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
