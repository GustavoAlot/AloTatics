"""Descriptive outcomes and intercept-only CR1 uncertainty, clustered by source game."""

from dataclasses import dataclass, field
from math import sqrt

from app.modules.meta.schemas import GroupStatistics, PlacementInterval

MIN_INTERVAL_GAMES = 30
Z_95 = 1.959963984540054


@dataclass(slots=True)
class GroupAccumulator:
    histogram: list[int] = field(default_factory=lambda: [0] * 8)
    games: int = 0
    cluster_n2: int = 0
    cluster_sum2: int = 0
    cluster_n_sum: int = 0

    def add_game(self, histogram: list[int]) -> None:
        n = sum(histogram)
        if not n:
            return
        value = sum((i + 1) * count for i, count in enumerate(histogram))
        self.games += 1
        self.cluster_n2 += n * n
        self.cluster_sum2 += value * value
        self.cluster_n_sum += n * value
        for index, count in enumerate(histogram):
            self.histogram[index] += count

    def statistics(self) -> GroupStatistics:
        n = sum(self.histogram)
        if not n:
            raise ValueError("Cannot describe an empty outcome group")
        total = sum((i + 1) * count for i, count in enumerate(self.histogram))
        mean = total / n
        variance = sum(count * (i + 1 - mean) ** 2 for i, count in enumerate(self.histogram)) / n
        positions = [(n - 1) // 2, n // 2]
        middle = []
        cumulative = 0
        for index, count in enumerate(self.histogram):
            for position in positions:
                if cumulative <= position < cumulative + count:
                    middle.append(index + 1)
            cumulative += count
        interval = None
        status: str = "too_few_lobbies"
        if self.games >= MIN_INTERVAL_GAMES:
            # Sum of squared within-game residual sums; no board-independence assumption.
            residual2 = max(
                0.0,
                self.cluster_sum2 - 2 * mean * self.cluster_n_sum + mean * mean * self.cluster_n2,
            )
            if residual2 > 1e-10:
                se = sqrt(self.games / (self.games - 1) * residual2) / n
                interval = PlacementInterval(
                    lower=round(max(1.0, mean - Z_95 * se), 3),
                    upper=round(min(8.0, mean + Z_95 * se), 3),
                )
                status = "available"
            else:
                status = "no_observed_variation"
        return GroupStatistics.model_validate(
            {
                "placement_counts": self.histogram,
                "median_placement": sum(middle) / 2,
                "placement_stddev": round(sqrt(variance), 3),
                "bottom_two_rate": round(sum(self.histogram[6:]) / n * 100, 2),
                "contributing_games": self.games,
                "uncertainty_status": status,
                "mean_placement_interval": interval,
            }
        )
