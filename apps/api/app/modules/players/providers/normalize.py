import re
from datetime import UTC, datetime

from pydantic import AliasChoices, BaseModel, Field, ValidationError

from app.core.errors import AppError
from app.modules.players.schemas import Match, Trait, Unit


class RiotUnit(BaseModel):
    character_id: str
    tier: int
    rarity: int | None = None
    items: list[int] = Field(default_factory=list)
    itemNames: list[str] = Field(default_factory=list)


class RiotParticipant(BaseModel):
    puuid: str
    placement: int
    level: int
    time_eliminated: float | None = None
    traits: list[Trait] = Field(default_factory=list)
    units: list[RiotUnit] = Field(default_factory=list)


class RiotMetadata(BaseModel):
    match_id: str


class RiotInfo(BaseModel):
    game_datetime: int
    game_length: float
    game_version: str
    tft_set_number: int
    queue_id: int = Field(validation_alias=AliasChoices("queue_id", "queueId"))
    tft_game_type: str | None = None
    participants: list[RiotParticipant]


class RiotMatch(BaseModel):
    metadata: RiotMetadata
    info: RiotInfo


def normalize_match(payload: object, puuid: str, expected_id: str) -> Match:
    try:
        raw = RiotMatch.model_validate(payload)
        if raw.metadata.match_id != expected_id:
            raise ValueError("Unexpected match ID")
        participants = [p for p in raw.info.participants if p.puuid == puuid]
        if len(participants) != 1:
            raise ValueError("Participant not uniquely present")
        player = participants[0]
        patch = re.search(r"\b(\d+\.\d+)\b", raw.info.game_version)
        return Match(
            id=raw.metadata.match_id,
            played_at=datetime.fromtimestamp(raw.info.game_datetime / 1000, tz=UTC),
            patch=patch.group(1) if patch else raw.info.game_version,
            game_version=raw.info.game_version,
            set_number=raw.info.tft_set_number,
            queue_id=raw.info.queue_id,
            game_type=raw.info.tft_game_type,
            placement=player.placement,
            level=player.level,
            duration_seconds=raw.info.game_length,
            survival_seconds=player.time_eliminated,
            units=[
                Unit(
                    character_id=u.character_id,
                    tier=u.tier,
                    rarity=u.rarity,
                    item_ids=u.items,
                    item_names=u.itemNames,
                )
                for u in player.units
            ],
            traits=player.traits,
        )
    except (ValidationError, ValueError, OverflowError, OSError):
        raise AppError(
            502,
            "riot_invalid_response",
            "A Riot retornou dados incompatíveis. Tente novamente mais tarde.",
        ) from None
