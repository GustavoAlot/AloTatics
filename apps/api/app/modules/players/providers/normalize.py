import re
from datetime import UTC, datetime

from pydantic import AliasChoices, BaseModel, Field, ValidationError

from app.core.errors import AppError
from app.modules.players.schemas import (
    AnonymousBoard,
    AnonymousLobby,
    FinalStats,
    Match,
    MatchAcquisition,
    Trait,
    Unit,
)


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
    gold_left: int | None = Field(default=None, ge=0, strict=True)
    last_round: int | None = Field(default=None, ge=0, strict=True)
    players_eliminated: int | None = Field(default=None, ge=0, strict=True)
    total_damage_to_players: int | None = Field(default=None, ge=0, strict=True)


def participant_stats(player: RiotParticipant) -> FinalStats | None:
    result = FinalStats(
        gold_left=player.gold_left,
        last_round=player.last_round,
        players_eliminated=player.players_eliminated,
        damage_to_players=player.total_damage_to_players,
    )
    return result if any(value is not None for value in result.model_dump().values()) else None


def participant_units(player: RiotParticipant) -> list[Unit]:
    return [
        Unit(
            character_id=u.character_id,
            tier=u.tier,
            rarity=u.rarity,
            item_ids=u.items,
            item_names=u.itemNames,
        )
        for u in player.units
    ]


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
            final_stats=participant_stats(player),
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


def normalize_acquisition(payload: object, puuid: str, expected_id: str) -> MatchAcquisition:
    try:
        return _normalize_acquisition(payload, puuid, expected_id)
    except (ValidationError, ValueError, OverflowError, OSError):
        raise AppError(502, "riot_invalid_response", "A Riot retornou um lobby inválido.") from None


def normalize_lobby(payload: object, expected_id: str) -> AnonymousLobby | None:
    """Normalize a complete final lobby without selecting or retaining a player identity."""
    try:
        raw = RiotMatch.model_validate(payload)
        if raw.metadata.match_id != expected_id:
            raise ValueError("Unexpected match ID")
        if (
            raw.info.queue_id not in (1090, 1100)
            or len(raw.info.participants) != 8
            or {p.placement for p in raw.info.participants} != set(range(1, 9))
        ):
            return None
        patch = re.search(r"\b(\d+\.\d+)\b", raw.info.game_version)
        return AnonymousLobby(
            played_at=datetime.fromtimestamp(raw.info.game_datetime / 1000, tz=UTC),
            patch=patch.group(1) if patch else raw.info.game_version,
            game_version=raw.info.game_version,
            set_number=raw.info.tft_set_number,
            queue_id=raw.info.queue_id,
            duration_seconds=raw.info.game_length,
            boards=[
                AnonymousBoard(
                    placement=p.placement,
                    level=p.level,
                    survival_seconds=p.time_eliminated,
                    units=participant_units(p),
                    traits=p.traits,
                    final_stats=participant_stats(p),
                )
                for p in sorted(raw.info.participants, key=lambda p: p.placement)
            ],
        )
    except (ValidationError, ValueError, OverflowError, OSError):
        raise AppError(502, "riot_invalid_response", "A Riot retornou um lobby inválido.") from None


def _normalize_acquisition(payload: object, puuid: str, expected_id: str) -> MatchAcquisition:
    selected = normalize_match(payload, puuid, expected_id)
    raw = RiotMatch.model_validate(payload)
    lobby = None
    if (
        selected.queue_id in (1090, 1100)
        and len(raw.info.participants) == 8
        and {p.placement for p in raw.info.participants} == set(range(1, 9))
    ):
        lobby = AnonymousLobby(
            played_at=selected.played_at,
            patch=selected.patch,
            game_version=selected.game_version,
            set_number=selected.set_number,
            queue_id=1090 if selected.queue_id == 1090 else 1100,
            duration_seconds=selected.duration_seconds,
            boards=[
                AnonymousBoard(
                    placement=p.placement,
                    level=p.level,
                    survival_seconds=p.time_eliminated,
                    units=participant_units(p),
                    traits=p.traits,
                    final_stats=participant_stats(p),
                )
                for p in sorted(raw.info.participants, key=lambda p: p.placement)
            ],
        )
    return MatchAcquisition(match=selected, lobby=lobby)
