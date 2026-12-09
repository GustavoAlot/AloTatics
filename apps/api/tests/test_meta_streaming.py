"""Streaming moments must match the existing bounded in-memory oracle exactly."""

import pytest
from test_meta_reference import lobby

from app.modules.meta.aggregate import materialize
from app.modules.meta.streaming import PreparedReference
from app.modules.players.schemas import Trait, Unit


def source_games(count=12):
    for index in range(count):
        game = lobby(index)
        for board in game.boards:
            board.units[0].item_names = ["A"] if (index + board.placement) % 2 else ["B", "C"]
            if board.placement <= (index % 4) + 1:
                board.units.append(Unit(character_id="TFT13_Garen", tier=1))
            if index == 0 and board.placement == 1:
                board.units.append(Unit(character_id="TFT13_Lux", tier=1))
            board.traits.append(Trait(name="TFT13_Arcanist", num_units=2, tier_current=1))
        yield (f"owned-{index}", f"{index:064x}", game)


@pytest.mark.parametrize("count", [1, 12, 35])
def test_disk_moments_and_absence_windows_equal_in_memory_results(count):
    games = list(source_games(count))
    expected_sample, expected, _ = materialize(games, 2)
    with PreparedReference() as prepared:
        prepared.compute(iter(games), count, 2)
        result = list(prepared.rows())
        assert prepared.sample.materialization_version == 4
        assert prepared.sample.game_count == expected_sample.game_count
        assert prepared.sample.snapshot_id != expected_sample.snapshot_id
        assert len(list(prepared.sources())) == count

    def keys(row):
        return (row["view"], row["window"], row["key"])

    expected = {keys(row): row for row in expected}
    assert {keys(row) for row in result} == set(expected)
    for row in result:
        original = expected[keys(row)]
        for field in [
            "count",
            "placement_sum",
            "wins",
            "top_four",
            "character_id",
            "stars",
            "cost",
            "details",
        ]:
            assert row[field] == original[field], (keys(row), field)


def test_stream_checks_completeness_order_queue_and_resources():
    with PreparedReference() as prepared, pytest.raises(ValueError):
        prepared.compute(source_games(1), 2, 1)
    with PreparedReference() as prepared, pytest.raises(ValueError):
        prepared.compute(reversed(list(source_games(2))), 2, 1)
    with PreparedReference(max_rows=1) as prepared, pytest.raises(ValueError):
        prepared.compute(source_games(2), 2, 1)
    with PreparedReference(timeout_seconds=0) as prepared, pytest.raises(TimeoutError):
        prepared.compute(source_games(1), 1, 1)
