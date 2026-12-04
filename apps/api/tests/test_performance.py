from datetime import UTC, datetime

import pytest

from app.modules.analytics.service import build_dashboard, calculate_metrics, grouped
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.schemas import Match


def sample(placement: int, **changes: object) -> Match:
    base = DemoMatchProvider().matches["demo-luna"][0].model_dump()
    return Match.model_validate({**base, "placement": placement, **changes})


def test_metrics_use_exact_deterministic_denominators() -> None:
    result = calculate_metrics([sample(p) for p in [1, 4, 5, 8]])
    assert result.average_placement == 4.5
    assert result.top_four_rate == 50
    assert result.win_rate == 25
    assert result.match_count == 4
    assert calculate_metrics([]).average_placement is None


def test_composition_grouping_never_combines_patch_set_or_queue() -> None:
    result = grouped(
        [sample(2), sample(3, patch="14.23"), sample(4, set_number=14), sample(5, queue_id=1090)]
    )
    assert len(result) == 4
    assert all(group.match_count == 1 for group in result)


def test_metrics_exclude_other_modes_and_default_to_latest_set() -> None:
    provider = DemoMatchProvider()
    data = [sample(2), sample(1, set_number=12), sample(1, queue_id=1160)]
    result = build_dashboard(provider.players[0], data, datetime.now(UTC), 20, None, None, 1100)
    assert result.metrics.match_count == 1
    assert result.metrics.average_placement == 2
    assert result.excluded_matches == 2
    assert result.available_sets == [13, 12]


@pytest.mark.parametrize("limit", [10, 20, 50])
def test_demo_is_stable_and_sample_windows_are_honest(limit: int) -> None:
    provider = DemoMatchProvider()
    result = build_dashboard(
        provider.players[1],
        provider.matches["demo-caio"],
        datetime.now(UTC),
        limit,
        None,
        None,
        1100,
    )
    assert result.metrics.match_count == limit
    assert result.comparison.previous.match_count == min(limit, 50 - limit)
    assert sum(result.distribution) == limit
