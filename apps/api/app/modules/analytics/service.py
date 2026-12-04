from collections import Counter, defaultdict
from datetime import datetime

from app.modules.analytics.schemas import (
    Comparison,
    Dashboard,
    Frequency,
    Metrics,
    PerformanceGroup,
)
from app.modules.players.schemas import Match, Player


def calculate_metrics(matches: list[Match]) -> Metrics:
    count = len(matches)
    return Metrics(
        match_count=count,
        average_placement=round(sum(m.placement for m in matches) / count, 2) if count else None,
        top_four_rate=round(100 * sum(m.placement <= 4 for m in matches) / count, 2)
        if count
        else None,
        win_rate=round(100 * sum(m.placement == 1 for m in matches) / count, 2) if count else None,
    )


def composition(match: Match) -> tuple[str, str]:
    active = sorted(
        (t for t in match.traits if t.tier_current > 0),
        key=lambda t: (-t.num_units, -t.tier_current, t.name),
    )
    label = active[0].name if active else "Sem trait ativa"
    return f"{match.set_number}:{match.patch}:{match.queue_id}:{label}", label


def grouped(matches: list[Match], by_patch: bool = False) -> list[PerformanceGroup]:
    groups: dict[str, list[Match]] = defaultdict(list)
    labels = {}
    for match in matches:
        key, label = (
            (f"{match.set_number}:{match.patch}:{match.queue_id}", match.patch)
            if by_patch
            else composition(match)
        )
        groups[key].append(match)
        labels[key] = label
    return [
        PerformanceGroup(key=key, label=labels[key], **calculate_metrics(items).model_dump())
        for key, items in sorted(groups.items(), key=lambda entry: (-len(entry[1]), entry[0]))
    ]


def frequencies(matches: list[Match], field: str) -> list[Frequency]:
    counter: Counter[str] = Counter()
    for match in matches:
        if field == "traits":
            names = {t.name for t in match.traits if t.tier_current > 0}
        elif field == "units":
            names = {u.character_id for u in match.units}
        else:
            names = {
                name
                for unit in match.units
                for name in (unit.item_names or [f"ID {item}" for item in unit.item_ids])
            }
        counter.update(names)
    return [
        Frequency(name=name, count=count)
        for name, count in sorted(counter.items(), key=lambda entry: (-entry[1], entry[0]))[:10]
    ]


def select_match_scope(
    stored: list[Match],
    patch: str | None,
    set_number: int | None,
    queue_id: int,
) -> tuple[list[Match], list[int], list[str]]:
    supported = [m for m in stored if m.queue_id == queue_id and 1 <= m.placement <= 8]
    supported.sort(key=lambda m: (m.played_at, m.id), reverse=True)
    available_sets = sorted({m.set_number for m in supported}, reverse=True)
    selected_set = (
        set_number if set_number is not None else (supported[0].set_number if supported else None)
    )
    in_set = [m for m in supported if m.set_number == selected_set]
    available_patches = list(dict.fromkeys(m.patch for m in in_set))
    filtered = [m for m in in_set if patch is None or m.patch == patch]
    filtered.sort(key=lambda m: (m.played_at, m.id), reverse=True)
    return filtered, available_sets, available_patches


def build_dashboard(
    player: Player,
    stored: list[Match],
    synced_at: datetime,
    limit: int,
    patch: str | None,
    set_number: int | None,
    queue_id: int,
) -> Dashboard:
    filtered, available_sets, available_patches = select_match_scope(
        stored, patch, set_number, queue_id
    )
    matches = filtered[:limit]
    recent, previous = calculate_metrics(matches), calculate_metrics(filtered[limit : limit * 2])
    comparison = Comparison(
        recent=recent,
        previous=previous,
        average_placement_delta=round(recent.average_placement - previous.average_placement, 2)
        if recent.average_placement is not None and previous.average_placement is not None
        else None,
        top_four_rate_delta=round(recent.top_four_rate - previous.top_four_rate, 2)
        if recent.top_four_rate is not None and previous.top_four_rate is not None
        else None,
    )
    limitations = [
        "Dados finais não mostram gastos por rodada, compras, rerolls ou decisões intermediárias.",
        "Grupos usam a trait ativa com mais unidades, não uma composição completa. "
        "Set, patch e fila ficam separados.",
        "Comparação usa duas janelas de até a quantidade selecionada. "
        "Amostras e patches podem diferir; não demonstram causalidade.",
        "Patch usa o prefixo de game_version da API, sem identificação independente de hotfixes.",
    ]
    if player.source == "demo":
        limitations.insert(
            0,
            "Perfil e partidas fictícios do Set 13. Não representam o meta atual.",
        )
    else:
        limitations.append(
            "Ranking, quando disponível, é o snapshot da última sincronização, "
            "não o elo histórico de cada partida. Imagens ainda não estão integradas."
        )
    if len(matches) < 10:
        limitations.append("Amostra pequena: evite conclusões fortes com menos de dez partidas.")
    return Dashboard(
        player=player,
        metrics=recent,
        matches=matches,
        distribution=[sum(m.placement == position for m in matches) for position in range(1, 9)],
        compositions=grouped(matches),
        patches=grouped(matches, by_patch=True),
        traits=frequencies(matches, "traits"),
        units=frequencies(matches, "units"),
        items=frequencies(matches, "items"),
        comparison=comparison,
        available_patches=available_patches,
        available_sets=available_sets,
        stored_matches=len(stored),
        excluded_matches=len(stored) - len(filtered),
        synced_at=synced_at,
        limitations=limitations,
    )
