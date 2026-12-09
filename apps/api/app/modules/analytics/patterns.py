"""Observational final-board groups, not causal estimates or global-meta rankings."""

import json
import re
from collections import defaultdict
from typing import Literal

from pydantic import Field

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.core.schemas import StrictModel
from app.modules.analytics.schemas import Dashboard, Metrics
from app.modules.analytics.service import calculate_metrics
from app.modules.players.catalog import UnitReference, unit_reference
from app.modules.players.identifiers import observation_name, resolve_character
from app.modules.players.observations import ObservationRepository
from app.modules.players.schemas import CharacterResolution, Match

Population = Literal["profile", "collected_lobbies"]
PatternView = Literal["unit_builds", "formations", "levels"]


class PatternGroup(StrictModel):
    key: str
    set_number: int
    patch: str
    patch_known: bool
    queue_id: int
    character_id: str | None = None
    stars: int | None = None
    item_names: list[str] = Field(default_factory=list)
    item_ids: list[int] = Field(default_factory=list)
    roster: list[str] = Field(default_factory=list)
    active_traits: list[str] = Field(default_factory=list)
    level: int | None = None
    metrics: Metrics
    observation_count: int
    small_sample: bool
    reference: UnitReference | None = None


class FinalField(StrictModel):
    field: Literal["gold_left", "last_round", "players_eliminated", "damage_to_players"]
    observed_count: int
    missing_count: int
    average: float | None


class PatternReport(StrictModel):
    status: Literal["ok", "no_evidence"] = "ok"
    reason: Literal["unknown_character", "ambiguous_character"] | None = None
    character_resolution: CharacterResolution | None = None
    population: Population
    source: Literal["demo", "riot"]
    view: PatternView
    game_count: int
    board_count: int
    reference_hash: str
    groups: list[PatternGroup]
    omitted_groups: int
    final_fields: list[FinalField]
    limitations: list[str]


def patterns(
    matches: list[Match],
    population: Population,
    source: Literal["demo", "riot"],
    view: PatternView,
    max_groups: int = 8,
    character_id: str | None = None,
) -> PatternReport:
    if not 1 <= max_groups <= 12:
        raise ValueError("Pattern output exceeds the bounded group count")
    if character_id is not None and view != "unit_builds":
        raise AppError(422, "pattern_invalid_scope", "Filtro de campeão exige a visão de builds.")
    resolution = (
        resolve_character(
            (
                (unit.character_id, observation_name(unit.character_id, match.set_number))
                for match in matches
                for unit in match.units
            ),
            character_id,
        )
        if character_id is not None
        else None
    )
    filter_id = resolution.character_id if resolution is not None else None
    groups: dict[str, list[Match]] = defaultdict(list)
    definitions: dict[str, dict[str, object]] = {}
    observations: dict[str, int] = defaultdict(int)
    seen_boards: set[str] = set()
    boards = []
    for match in matches:
        # Corpus IDs identify game+placement, never a participant across games.
        board_key = f"{match.id}:{match.placement}"
        if board_key in seen_boards:
            continue
        seen_boards.add(board_key)
        boards.append(match)
        scope: dict[str, object] = dict(
            set_number=match.set_number,
            patch=match.patch,
            queue_id=match.queue_id,
            patch_known=bool(re.fullmatch(r"\d+\.\d+", match.patch)),
        )
        values: list[dict[str, object]]
        if view == "unit_builds":
            values = [
                dict(
                    character_id=u.character_id,
                    stars=u.tier,
                    item_names=sorted(u.item_names),
                    item_ids=sorted(u.item_ids),
                )
                for u in match.units
                if resolution is None or (filter_id is not None and u.character_id == filter_id)
            ]
        elif view == "formations":
            # Exact roster multiset + active trait/tier signatures, not just dominant trait.
            values = [
                dict(
                    roster=sorted(u.character_id for u in match.units),
                    active_traits=sorted(
                        f"{t.name}:{t.tier_current}" for t in match.traits if t.tier_current > 0
                    ),
                )
            ]
        else:
            values = [dict(level=match.level)]
        seen_groups: set[str] = set()
        for value in values:
            definition = {**scope, **value}
            key = content_hash({"view": view, **definition})
            observations[key] += 1
            definitions[key] = definition
            # Duplicate copies of an identical build count once per final board outcome.
            if key not in seen_groups:
                groups[key].append(match)
                seen_groups.add(key)
    ordered = sorted(groups, key=lambda key: (-len(groups[key]), key))
    rows = [
        PatternGroup.model_validate(
            dict(
                key=key,
                **definitions[key],
                metrics=calculate_metrics(groups[key]).model_dump(),
                observation_count=observations[key],
                small_sample=len(groups[key]) < 10,
            )
        )
        for key in ordered[:max_groups]
    ]
    for row in rows:
        if row.character_id is not None:
            row.reference = unit_reference(row.set_number, row.patch, row.character_id)
    fields = []
    for name in ("gold_left", "last_round", "players_eliminated", "damage_to_players"):
        actual = [
            value
            for m in boards
            if m.final_stats is not None
            if (value := getattr(m.final_stats, name)) is not None
        ]
        fields.append(
            FinalField.model_validate(
                dict(
                    field=name,
                    observed_count=len(actual),
                    missing_count=len(boards) - len(actual),
                    average=round(sum(actual) / len(actual), 2) if actual else None,
                )
            )
        )
    report = PatternReport(
        status="ok" if rows else "no_evidence",
        reason=("ambiguous_character" if resolution.status == "ambiguous" else "unknown_character")
        if resolution is not None and resolution.character_id is None
        else None,
        character_resolution=resolution,
        population=population,
        source=source,
        view=view,
        game_count=len({m.id for m in boards}),
        board_count=len(boards),
        reference_hash=content_hash([m.model_dump(mode="json") for m in boards]),
        groups=rows,
        omitted_groups=max(0, len(ordered) - len(rows)),
        final_fields=fields,
        limitations=[
            "Amostra local de quadros finais, sem representatividade do meta. "
            "Associação não prova causalidade.",
            "Grupos separam set, versão informada e fila. "
            "Versão não confirmada não sustenta recomendação de patch.",
            "Ordenação por quantidade observada; menos de dez resultados por grupo exige cautela.",
            "Itens preservam nomes, IDs e repetições. "
            "Codificações diferentes podem fragmentar o mesmo item.",
            "Nível e ouro são finais; não mostram quando subir, quanto roletar "
            "ou quais decisões foram tomadas.",
            "Dano é causado aos jogadores, não dano de campeões. "
            "Última rodada é o índice bruto da API.",
        ],
    )
    if population == "collected_lobbies":
        report.limitations.append(
            "Até 500 lobbies recentes consultados por perfis pesquisados; inclui o próprio "
            "jogador e os adversários, sem grupo de controle independente. "
            "Um lobby contribui com oito resultados correlacionados."
        )
    if source == "demo":
        report.limitations.append(
            "Dados fictícios de demonstração; não há lobbies simulados adicionais."
        )
    return report


class PatternService:
    def __init__(self, observations: ObservationRepository):
        self.observations = observations

    def report(
        self,
        dashboard: Dashboard,
        population: Population,
        view: PatternView,
        patch: str | None,
        max_groups: int = 8,
        character_id: str | None = None,
    ) -> PatternReport:
        matches = dashboard.matches
        if population == "collected_lobbies":
            matches = []
            if dashboard.matches:
                first = dashboard.matches[0]
                for key, lobby in self.observations.lobbies(
                    dashboard.player.source, first.set_number, first.queue_id, patch
                ):
                    for board in lobby.boards:
                        matches.append(
                            Match(
                                id=key,
                                played_at=lobby.played_at,
                                patch=lobby.patch,
                                game_version=lobby.game_version,
                                set_number=lobby.set_number,
                                queue_id=lobby.queue_id,
                                duration_seconds=lobby.duration_seconds,
                                **board.model_dump(),
                            )
                        )
        return patterns(
            matches, population, dashboard.player.source, view, max_groups, character_id
        )

    def tool_report(
        self,
        dashboard: Dashboard,
        population: Population,
        view: PatternView,
        patch: str | None,
        character_id: str | None = None,
    ) -> dict[str, object]:
        result = self.report(dashboard, population, view, patch, 3, character_id)
        # Whole rows are omitted rather than silently truncating item/roster identities.
        while result.groups and len(result.model_dump_json()) > 4300:
            result.groups.pop()
            result.omitted_groups += 1
        if len(result.model_dump_json()) > 4300:
            raise ValueError("Pattern metadata exceeds the bounded tool budget")
        payload = dict(json.loads(result.model_dump_json()))
        # URLs must be resolved from current-turn RAG records, not arbitrary tool text.
        for group in payload["groups"]:
            if group["reference"] is not None:
                group["reference"].pop("source_urls")
        return payload
