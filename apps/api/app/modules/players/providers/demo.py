"""Expand a small, versioned fixture definition. No RNG or fabricated live API calls."""

import json
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel

from app.core.config import REPOSITORY_ROOT
from app.core.errors import AppError
from app.modules.players.schemas import Match, Player, ResolvedPlayer, Trait, Unit


class CompositionFixture(BaseModel):
    trait: str
    units: list[str]
    trait_units: int


class ProfileFixture(BaseModel):
    id: str
    game_name: str
    tag_line: str
    rank: str
    results: list[tuple[int, int, int]]


class DemoFixture(BaseModel):
    set_number: int
    compositions: list[CompositionFixture]
    profiles: list[ProfileFixture]


class DemoMatchProvider:
    def __init__(self) -> None:
        fixture = DemoFixture.model_validate(
            json.loads((REPOSITORY_ROOT / "data/fixtures/demo.json").read_text(encoding="utf-8"))
        )
        self.players: list[Player] = []
        self.matches: dict[str, list[Match]] = {}
        for definition in fixture.profiles:
            player = Player(
                id=definition.id,
                game_name=definition.game_name,
                tag_line=definition.tag_line,
                source="demo",
                rank=definition.rank,
            )
            self.players.append(player)
            matches = []
            half = len(definition.results) // 2
            for index, (placement, level, composition) in enumerate(definition.results):
                board = fixture.compositions[composition]
                newer = index >= half
                base = (
                    datetime(2024, 12, 12, 18, tzinfo=UTC)
                    if newer
                    else datetime(2024, 11, 29, 18, tzinfo=UTC)
                )
                played_at = base + timedelta(hours=8 * (index - half if newer else index))
                patch = "14.24" if newer else "14.23"
                units = [
                    Unit(
                        character_id=name,
                        tier=2 if i < 6 else 1,
                        item_names=["TFT_Item_JeweledGauntlet"] if i == 3 else [],
                    )
                    for i, name in enumerate(board.units[:level])
                ]
                matches.append(
                    Match(
                        id=f"DEMO_{definition.id.removeprefix('demo-').upper()}_{index + 1:03}",
                        played_at=played_at,
                        patch=patch,
                        game_version=f"Version {patch}.1 (demo)",
                        set_number=fixture.set_number,
                        queue_id=1100,
                        game_type="standard",
                        placement=placement,
                        level=level,
                        duration_seconds=2100,
                        survival_seconds=2100 if placement <= 2 else 2100 - (placement - 2) * 105,
                        units=units,
                        traits=[
                            Trait(
                                name=board.trait,
                                num_units=min(level, board.trait_units),
                                tier_current=3,
                                style=3,
                            )
                        ],
                    )
                )
            self.matches[player.id] = list(reversed(matches))

    async def get_player(self, game_name: str, tag_line: str, region: str) -> ResolvedPlayer:
        for player in self.players:
            if (player.game_name.casefold(), player.tag_line.casefold(), player.region) == (
                game_name.casefold(),
                tag_line.casefold(),
                region,
            ):
                return ResolvedPlayer(profile=player, puuid=player.id)
        raise AppError(404, "demo_not_found", "Selecione um dos perfis demonstrativos disponíveis.")

    async def get_matches(self, puuid: str, limit: int) -> list[str]:
        return [match.id for match in self.matches.get(puuid, [])[:limit]]

    async def get_match_details(self, match_id: str, puuid: str) -> Match:
        for match in self.matches.get(puuid, []):
            if match.id == match_id:
                return match.model_copy(deep=True)
        raise AppError(404, "match_not_found", "Partida demonstrativa não encontrada.")
