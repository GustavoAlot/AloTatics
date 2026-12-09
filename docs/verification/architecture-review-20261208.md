# Software and AI engineering review — 2026-12-08

## Verdict and scope

The project is a credible modular portfolio application with substantive deterministic data processing, constrained tool calling, versioned retrieval and persistent audit metadata. The feature boundaries are useful and worth retaining. It is **not currently an operational regional-scale ingestion service or a horizontally scalable public inference service**. Extensibility of code is different from verified capacity or production readiness.

This review read implementation and architecture records, reproduced targeted behaviors with owned in-memory fixtures, inspected current anonymous reference metadata and a read-only SQLite query plan, and reran local checks. It changed no application logic, quotas, source data, keys or runtime audience. No generation, embedding, acquisition, push or publication was performed. Findings below remain open unless explicitly marked as an existing strength.

## Immediate findings

### F1 — Low-support unit comparison is guarded on only one side

- Location: `apps/api/app/modules/meta/repository.py`, `report`, counterpart calculation around lines 615–628; `MetaQuery.min_samples` accepts one.
- Reproduction: an owned fixture has one board containing Garen and 79 without. With `min_samples=1`, the result has `small_sample=true`, `counterpart_small_sample=false` and a published placement delta of `-3.544`.
- Impact: the new guard suppresses a delta for an unsupported without-unit group, but allows the inverse case. A model can therefore receive an apparently precise comparison from one with-unit observation. The normal default of twenty prevents this particular case; the tool explicitly permits lower exploratory thresholds.
- Recommendation: require adequate support in **both** groups before returning comparative deltas. Keep descriptive outcomes available, and expose an explicit two-sided comparison status. Add tests with each side scarce, both scarce, and both sufficient. Do not remove exploratory access or solve this only with prompt wording.

### F2 — Entity resolution is not shared by all model-facing paths

- Locations: `modules/meta/repository.py:resolve_character`, `modules/analytics/patterns.py:patterns`, `modules/coach/tools.py:PatternArguments` and observed-pattern dispatch.
- Reproduction: the same owned Jinx board yields zero personal pattern groups for `character_id="jinx"`, and one for `TFT13_Jinx`. Meta queries support a unique stored display name, while the observed-pattern tool still documents/requires the canonical ID. This is a contract inconsistency, not proof that every natural-language Jinx question fails: the model may obtain the canonical ID through another tool first.
- Additional real-data lookup: `Kai'Sa` and `K'Sante` return `unknown_character`, while `kaisa` and `ksante` resolve correctly. The earlier exhaustive lowercase check covered stored display labels, not all common player spellings.
- Impact: equivalent user intents can take different lookup paths or spend extra calls resolving identifiers. A JSON-schema-valid string still may not name the intended entity.
- Recommendation: one scoped identifier/alias resolver exercised by meta and personal-pattern queries. Preserve canonical stored IDs, distinguish ambiguous/unknown input and support reviewed punctuation/space aliases. Avoid fuzzy arbitrary choice or cross-set lookup.

### F3 — Valid references do not verify the generated claim

- Location: `modules/coach/service.py:validate_answer` checks structured output, known/nonempty current evidence, allowed source IDs, URLs and requested-window coverage.
- Impact: those valuable controls do not establish that an answer copied the right number, associated it with the right group or made a sound strategic inference. Past Ahri cases already demonstrated that a referenced tool can coexist with an unsupported sentence.
- Recommendation: expand the existing manual quality rubric into a reproducible suite of frozen questions, expected tool/filter choices, correct numerical facts, acceptable partial answers and held-out cases. Evaluate relevance and strategic specificity separately from orchestration. Consider structured numerical claims bound to evidence/group/metric identifiers so their values and scope can be checked deterministically. Narrative interpretation still needs review.

## Regional-scale blockers

| Area | Current evidence | Required evolution before broad regional operation |
| --- | --- | --- |
| Discovery and coverage | High-tier seed sampling, up to fifty selected seeds, three history pages, 1,000-game target; all final opponents do not have verified historical high elo | Define the ranked population, coverage/freshness targets and an authorized discovery strategy; measure overlap, gaps and sampling bias |
| Job execution | `MetaService` starts an `asyncio.Task` inside the API; restart pauses checkpoints rather than providing an independent durable executor | Move long-running collection/rebuild execution to a separate worker with durable jobs, ownership, retries and recovery; retain explicit initiation until separately authorized |
| Process model | `RuntimeLease` excludes another API using the database, including PostgreSQL; inference and provider coordination rely on local asyncio locks | Redesign job claims and quotas/concurrency transactionally before permitting several instances; do not simply disable the safety lease |
| Computation | Full bounded materialization in memory; 1,000 lobbies, 500,000 group/window rows, sixty-second calculation limit | Batch/partition by set, version and time; measure whether partial recomputation or incremental state is warranted; bound and observe memory and backlog |
| Storage and reads | SQLite local; nested JSON filters and derived sorting; only a scope/view/window/count index on groups | Run the actual reference paths on PostgreSQL, inspect plans under realistic volume/concurrency and add targeted columns/expression indexes only for measured query needs |
| Reproducibility and retention | At most 2,000 source lobbies, thirty days, eight snapshots; input hashes and tool results are retained, but source lobbies can expire | Define the replay/audit period and align source archives, aggregate retention and deletion; a hash is not a substitute for retained source content |
| Provider limits | Good serial pacing, retries and Retry-After in one shared client | Coordinate key/region/method quotas across workers; preserve official limits and obtain appropriate access for the intended audience/volume |
| Public usage | Live/private routes deliberately local-only; public candidate is fixture-only | Design anonymous access/data isolation/abuse protection and validate hosted operation before any public live launch; login is not inherently required by the product |

The Riot endpoints used here retrieve histories per player and details per match; increasing a target is not equivalent to acquiring an entire regional dataset. Riot documents application, method and service rate limits, and distinguishes personal/development use from approved public production access. See the [official match contract](https://developer.riotgames.com/api-details/tft-match-v1) and [portal documentation](https://developer.riotgames.com/docs/portal#web-apis_rate-limiting). This review did not request expanded access or start new discovery.

## Data quality before additional volume

The current reference still reports 487 games, 3,896 final boards and an unidentified patch. Its 147,511 group/window rows demonstrate meaningful work, but do not establish regional representativeness or capacity at larger volume. There is no authorized automatic freshness pipeline. Rebuilding improves derived statistics; it does not add recent games or identify the patch.

Core classification still prioritizes item records/stars and dominant trait. It can select a tank rather than a carry. `builds` means an observed equipped combination, including one- or two-record combinations; the implementation does not automatically classify a completed three-item BiS. A larger dataset does not correct those semantic definitions. Versioned static metadata, reviewed unit roles/archetype rules, item classification and patch/freshness checks should precede stronger strategic claims. Riot has documented Set 19 Data Dragon format/identifier changes, so metadata ingestion should be explicit and regression-tested against reviewed samples, not based on guessed fields. [Official TFT documentation](https://developer.riotgames.com/docs/tft).

The clustered mean interval correctly addresses within-lobby outcome dependence for its stated approximation, but does not remove repeated-player dependence across games, selection bias, confounding or multiple ranking comparisons. The operational thirty-lobby threshold is not a broad calibration result. Do not use it as a claim that a group is definitively better or that an item caused the result.

A further consistency improvement is to pin one reference snapshot for a multi-query Coach turn. Today each reference query selects the latest eligible snapshot independently. Publication between two reads could change the sampled cohort; each result remains traceable, but there is no explicit turn-level pin. This is an identified concurrency risk, not a reproduced user failure in this review.

## Maintainability assessment

Strengths: `apps/web` and `apps/api` have an explicit typed HTTP boundary; backend modules own their feature models/schemas/providers/services; statistics and retrieval are separate from generation; provider protocols enable credential-free tests; architecture tests enforce foundational dependency direction and an acyclic feature graph. SQLAlchemy/Alembic, idempotent sends, conservative reservations, atomic publication, private source manifests and correlated logs are exercised behavior, not empty scaffolding.

There are specific concentration points rather than a reason to reorganize the entire repository:

- `meta/repository.py` has 691 lines and a 288-line `report` combining query construction, entity resolution, mapping, comparison and statistical output assembly.
- `coach/service.py` has 672 lines; `run_loop` spans 218, mixing native-loop control, accounting, context fitting, dispatch and publication.
- `meta/service.py:run` spans 159 lines of collection workflow.

Length alone is not a defect. Extracting exercised query/scope/mapping helpers and coherent orchestration steps would make changes easier to reason about. Retain the modular monolith and a separate heavy-work executor; additional distributed components should follow a measured need.

The real read-only SQLite plan uses `ix_meta_group_query` for snapshot/view/window/count and a temporary B-tree for the average-placement sort. That is acceptable evidence for the current bounded workload, not proof that JSON filters and computed ordering are indexed efficiently for regional scale. No capacity extrapolation from this plan was made.

## Verification and limitations

- Fresh local run: **362 API tests passed, two optional PostgreSQL tests skipped; 55 frontend tests passed**.
- Ruff lint/format and strict mypy passed; frontend ESLint and TypeScript passed.
- The two reproduced gaps above are outside the existing successful regression cases. Passing suites do not contradict the findings; they reveal missing coverage.
- The configured CI includes a PostgreSQL service, but the reference test fixture still explicitly uses SQLite. Merely starting PostgreSQL in CI does not run all new reference queries on it. Hosted CI execution is not established by these local checks.
- No new web build, load/soak test, live PostgreSQL/pgvector run, browser visual/E2E review or real-model generation was performed for this review.
- Current database file size at inspection: 197,406,720 bytes, including other application activity and retained snapshots; this is not a per-game storage estimate.

Reproductions and read-only plan/scope evidence are in ignored `.artifacts/reviews/architecture-review-repros-20261208.json` and `.artifacts/reviews/architecture-review-scope-20261208.json`. The reproduction script uses owned in-memory fixtures; real-data checks read only anonymous reference metadata and name resolution.

## Recommended implementation order

1. Correct two-sided comparison eligibility and unify scoped entity resolution across tools; cover the demonstrated misses.
2. Establish semantic evaluation cases and improve patch/item/archetype/freshness metadata, preserving honest unavailable states.
3. Refactor the concentrated query/orchestration methods without changing contracts, and test the reference paths on PostgreSQL.
4. Set realistic growth targets, run measured ingestion/query/concurrency workloads, and only then introduce a durable worker and batch-oriented aggregation where justified.
5. Treat broad regional acquisition and public live usage as separate approved operating scopes, with provider access, privacy, consumption and observability requirements resolved before enabling them.
