from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from app.core.schemas import StrictModel
from app.modules.players.schemas import CharacterResolution

MetaView = Literal[
    "compositions",
    "champions",
    "builds",
    "items",
    "composition_items",
    "composition_builds",
    "composition_units",
    "composition_roles",
    "champion_roles",
    "composition_balance",
    "traits",
    "contestation",
]
MetaSort = Literal[
    "frequency",
    "average_placement",
    "top_four_rate",
    "win_rate",
    "improvement",
    "deterioration",
    "bottom_two_rate",
]


class CollectionRequest(StrictModel):
    target_games: int = Field(default=1000, ge=10, le=100000, strict=True)
    seed_count: int = Field(default=30, ge=1, le=5000, strict=True)
    set_number: int = Field(ge=1, le=100, strict=True)
    patch: str | None = Field(default=None, pattern=r"^\d+\.\d+$", max_length=12)
    lookback_days: int = Field(default=7, ge=1, le=14, strict=True)
    max_requests: int = Field(default=1500, ge=5, le=250000, strict=True)
    history_pages_per_seed: int = Field(default=3, ge=1, le=100, strict=True)


class CollectionState(StrictModel):
    id: str
    status: Literal["queued", "running", "paused", "complete", "failed"]
    phase: Literal["discovery", "collection", "publication", "done"] = "discovery"
    request: CollectionRequest
    started_at: datetime
    updated_at: datetime
    requests_reserved: int = 0
    seeds_selected: int = 0
    candidates: int = 0
    examined: int = 0
    accepted: int = 0
    reused: int = 0
    skipped: int = 0
    error_code: str | None = None
    retry_at: datetime | None = None
    snapshot_count: int = 0


class MetaQuery(StrictModel):
    view: MetaView = "compositions"
    strategy: Literal["reroll"] | None = Field(
        default=None,
        description="Reroll candidates: three-star cost 1–3 builds with three item records; "
        "not proof of slow-roll execution.",
    )
    sort: MetaSort = "frequency"
    character_id: str | None = Field(default=None, min_length=1, max_length=100)
    stars: int | None = Field(default=None, ge=1, le=4, strict=True)
    cost: int | None = Field(default=None, ge=1, le=10, strict=True)
    min_samples: int = Field(default=20, ge=1, le=1000, strict=True)
    top_k: int = Field(default=5, ge=1, le=8, strict=True)
    compare_recent_count: int | None = Field(default=None, ge=1, le=10, strict=True)
    composition_key: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    trait_name: str | None = Field(default=None, min_length=1, max_length=100)
    role: Literal["primary_carry", "secondary_carry", "tank"] | None = None
    min_item_records: int | None = Field(
        default=None,
        ge=1,
        le=10,
        strict=True,
        description="Mínimo de registros de itens na build; três registros "
        "não confirmam três itens completos.",
    )

    @model_validator(mode="after")
    def comparison_view(self) -> "MetaQuery":
        if self.strategy == "reroll":
            if self.view not in {"builds", "composition_builds"}:
                raise ValueError("Reroll candidates require a build view")
            if self.cost is not None and self.cost not in {1, 2, 3}:
                raise ValueError("Reroll candidates require cost 1, 2 or 3")
            if self.stars not in {None, 3}:
                raise ValueError("Reroll candidates require three stars")
            if self.min_item_records is not None and self.min_item_records < 3:
                raise ValueError("Reroll candidates require at least three item records")
            self.stars = 3
            self.min_item_records = self.min_item_records or 3
        if self.role is not None and self.view not in {"composition_roles", "champion_roles"}:
            raise ValueError("Role filtering requires a role view")
        if self.view in {"composition_roles", "champion_roles"} and self.stars is not None:
            raise ValueError("Role views pool stars and do not support star filtering")
        if self.min_item_records is not None and self.view not in {"builds", "composition_builds"}:
            raise ValueError("Item record count only applies to build views")
        if self.compare_recent_count is not None and (
            self.view != "compositions"
            or self.sort in {"improvement", "deterioration"}
            or self.character_id is not None
            or self.stars is not None
            or self.cost is not None
            or self.composition_key is not None
            or self.trait_name is not None
        ):
            raise ValueError("Personal comparison requires unfiltered full-window compositions")
        if self.composition_key is not None and self.view not in {
            "composition_items",
            "composition_builds",
            "composition_units",
            "composition_roles",
            "composition_balance",
            "contestation",
        }:
            raise ValueError("Composition scope is only supported for contextual views")
        if self.view in {
            "compositions",
            "composition_units",
            "composition_balance",
            "traits",
            "contestation",
        } and (self.cost is not None or self.stars is not None):
            raise ValueError("This view does not support cost or star filtering")
        if (
            self.view in {"traits", "contestation", "composition_balance"}
            and self.character_id is not None
        ):
            raise ValueError("Select a trait or composition, not a champion, in this view")
        if self.trait_name is not None and self.view in {
            "champions",
            "champion_roles",
            "builds",
            "items",
        }:
            raise ValueError("Use a contextual view to filter by trait")
        return self


class Outcome(StrictModel):
    board_count: int
    average_placement: float
    top_four_rate: float
    win_rate: float
    presence_rate: float


class PlacementInterval(StrictModel):
    lower: float
    upper: float


class GroupStatistics(StrictModel):
    placement_counts: list[int] = Field(min_length=8, max_length=8)
    median_placement: float
    placement_stddev: float
    bottom_two_rate: float
    contributing_games: int
    uncertainty_method: Literal["lobby_cluster_normal_95"] = "lobby_cluster_normal_95"
    uncertainty_status: Literal["available", "too_few_lobbies", "no_observed_variation"]
    mean_placement_interval: PlacementInterval | None = None


class MetaGroup(StrictModel):
    item_labels: list[str] = Field(default_factory=list)
    item_categories: list[str] = Field(default_factory=list)
    role: Literal["primary_carry", "secondary_carry", "tank"] | None = None
    equipment_balance: (
        Literal["damage_heavy", "defense_heavy", "balanced", "unclassified"] | None
    ) = None
    item_record_count: int | None = None
    key: str | None = None
    label: str
    character_id: str | None = None
    stars: int | None = None
    cost: int | None = None
    item_names: list[str] = Field(default_factory=list)
    item_ids: list[int] = Field(default_factory=list)
    units: list[str] = Field(default_factory=list)
    trait: str | None = None
    trait_tier: int | None = None
    trait_units: int | None = None
    composition_key: str | None = None
    composition_label: str | None = None
    unit_present: bool | None = None
    contest_size: int | None = None
    statistics: GroupStatistics | None = None
    counterpart: Outcome | None = None
    counterpart_statistics: GroupStatistics | None = None
    counterpart_small_sample: bool | None = None
    comparison_status: (
        Literal[
            "sufficient",
            "insufficient_with",
            "insufficient_without",
            "insufficient_both",
            "no_counterpart",
        ]
        | None
    ) = None
    counterpart_placement_delta: float | None = None
    counterpart_top_four_delta: float | None = None
    context_board_count: int | None = None
    context_presence_rate: float | None = None
    context_game_rate: float | None = None
    outcome: Outcome
    previous: Outcome | None = None
    placement_improvement: float | None = None
    small_sample: bool


class ReferenceSample(StrictModel):
    snapshot_id: str
    source: Literal["riot"] = "riot"
    platform: Literal["BR1"] = "BR1"
    queue_id: Literal[1100] = 1100
    set_number: int
    patch: str | None
    patch_known: bool
    game_count: int
    board_count: int
    recent_boards: int
    previous_boards: int
    oldest_game_at: datetime
    newest_game_at: datetime
    computed_at: datetime
    seeds_selected: int
    algorithm: str
    statistics_version: int = 1
    materialization_version: int = 2
    catalog_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    source_hash: str
    stale: bool = False


class CoreComparison(StrictModel):
    recent_index: int
    core: str | None
    status: Literal[
        "matched", "below_min_samples", "not_observed", "incompatible_scope", "missing_board"
    ]
    reference: Outcome | None = None


class RecentCoreComparison(StrictModel):
    requested_count: int
    analyzed_count: int
    matched_count: int
    complete: bool
    matches: list[CoreComparison]


class TraitResolution(StrictModel):
    requested: str
    status: Literal["exact_id", "resolved_name", "not_found", "ambiguous"]
    trait: str | None = None
    candidate_ids: list[str] = Field(default_factory=list, max_length=5)


class RebuildResult(StrictModel):
    sample: ReferenceSample
    group_count: int
    duration_ms: int


class ReferenceMetadata(StrictModel):
    unit_count: int
    units_with_reviewed_cost: int
    cost_status: Literal["available", "partial", "unavailable"]
    item_classification: Literal["unavailable", "authored_equipment_v1"] = "unavailable"
    cost_scope: Literal["exact_patch", "reviewed_same_set", "unavailable"] = "unavailable"
    item_record_semantics: str = (
        "max(item_names length, item_ids length); not verified completed items"
    )


class MetaReport(StrictModel):
    metadata: ReferenceMetadata | None = None
    status: Literal["ok", "unavailable", "no_evidence"]
    reason: (
        Literal[
            "no_compatible_snapshot",
            "cost_data_unavailable",
            "no_groups_meet_filters",
            "unknown_character",
            "ambiguous_character",
            "unknown_trait",
            "ambiguous_trait",
            "unknown_composition",
            "statistics_not_materialized",
            "tool_output_limit",
        ]
        | None
    ) = None
    query: MetaQuery
    sample: ReferenceSample | None = None
    groups: list[MetaGroup] = Field(default_factory=list)
    character_resolution: CharacterResolution | None = None
    trait_resolution: TraitResolution | None = None
    comparison: RecentCoreComparison | None = None
    limitations: list[str]


class MetaReferenceNotice(StrictModel):
    """Small server-owned player disclosure; no lineage IDs or execution metadata."""

    game_count: int = Field(ge=1)
    board_count: int = Field(ge=8)
    set_number: int = Field(ge=1)
    patch: str | None
    updated_at: datetime
    stale: bool

    @classmethod
    def from_sample(cls, sample: ReferenceSample) -> "MetaReferenceNotice":
        return cls(
            game_count=sample.game_count,
            board_count=sample.board_count,
            set_number=sample.set_number,
            patch=sample.patch,
            updated_at=sample.computed_at,
            stale=sample.stale,
        )
