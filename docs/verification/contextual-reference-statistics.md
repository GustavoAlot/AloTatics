# Contextual reference statistics — 2026-12-07

Scope and methodology: [ADR 0016](../decisions/0016-contextual-reference-statistics.md). All inputs are post-game final boards; no new Riot acquisition, provider generation, embedding, quota/model change or public operation was required.

## Implemented coverage

| Requested improvement | Actual implementation |
| --- | --- |
| Items/builds within a composition | `composition_items` and `composition_builds`, exact core key, subject champion and actual stars; explicit within-core denominator |
| Unit variations | `composition_units`, observed with/without partition, counts, outcomes and paired descriptive deltas only above minimum counterpart support |
| Synergy tiers | `traits`, exact trait identity, active tier and observed unit count; unique formatted-name resolution |
| Final contention | `contestation`, count of identical final cores per source lobby, outcomes and distinct-game frequency |
| Distribution/consistency | Eight-position histogram, median, population standard deviation and bottom-two rate; risk sorting |
| Uncertainty | Approximate mean-placement CR1 cluster-normal 95% interval, minimum thirty contributing games, explicit missing/degenerate status |

SQL queries use the published group rows. They do not reload source lobbies or call providers. Statistics are computed for the same all/recent/previous windows as existing outcomes. Core keys and legacy base counters remain unchanged; only the snapshot/materialization version changes.

## Credential-free validation

Owned simulated cohorts test conditional item/build filtering, duplicate unit copies, disjoint with/without denominators, sparse counterparts, exact-core isolation even under the same champion/trait, trait tiers/counts, final contention game versus board frequency, matched trend denominators and unsupported filter rejection. A hand-calculated thirty-game example verifies clustered residual variance, while zero cluster variation and insufficient games produce no false zero-width interval.

Rebuild tests cover missing/altered source rejection, atomic rollback, preservation of the previous snapshot, idempotency, collection/rebuild exclusion, cancellation settlement, resource bounds and private HTTP access. An end-to-end native replay reads composition summaries then contextual items and finishes with actual references under the unchanged three-call/24,000-character bounds. Long optional example rosters are explicitly omitted while returned distributions and source references remain intact. No real model chooses tools in these tests.

Final local validation: **362 API tests passed, two optional PostgreSQL tests skipped; all 56 offline evaluation cases passed** (19 Coach/window, 25 retrieval/resilience, 12 guardrails). Ruff lint/format passed for 164 files; strict mypy passed for 105 app files. Readiness and final private HTTP checks returned 200. Optional PostgreSQL checks require a server and are not represented as live verification. No frontend source/contract changed in this milestone.

## Actual saved cohort

Backup: `.artifacts/backups/before-context-statistics-20261207.db`, with its verified manifest. The explicit local rebuild reused **487 games / 3,896 boards**, eight selected seeds and the exact existing unknown-patch Set 19 scope. It published **147,511 group/window rows** in **12,679 ms**, including loading, calculation and publication. This is one actual local run, not a general throughput benchmark. No new games or current patch identity were inferred.

Seven direct-loopback HTTP queries returned usable composition, contextual item/build/unit, trait-tier, contention and bottom-two results. The six additional view/risk queries took **9.26–46.88 ms** in that check. Later query-only additions expose within-core denominators and paired deltas; they do not require materialization again. Detailed actual responses/timings are retained in ignored `.artifacts/reviews/context-statistics-live-20261207.json`.

For example, the unchanged Ahri · KDA group has 315 board outcomes from 256 contributing games. Its distribution is `[51,47,50,45,46,32,28,16]`, median 4, standard deviation 2.089, bottom-two rate 13.97%, and approximate mean interval 3.651–4.101. This describes that specific observed core and scope, not the whole game meta. Its final contention groups contain 199/55/2 games with one/two/three identical final cores respectively; the corresponding board counts are 199/110/6. This exercises the distinct denominator calculation with real retained data.

The Leona comparison also exposed a practical low-support case: 314 of this core's 315 boards contain her, leaving only one without. The backend retains those counts and marks the comparison small; it does not publish an apparently precise impact delta from that one board. The model should still be able to explain prevalence without claiming indispensability.

Read-only comparison against the backup checked **all seventeen original tables**, with **zero changed or missing original rows**. All **42,624 original base group/window counters** also match the new snapshot by view/window/key, with zero counter changes or missing groups. SQLite integrity is `ok`, with zero foreign-key violations. Evidence: `.artifacts/reviews/context-statistics-preservation-20261207.json`. The database contained 197,373,952 bytes at inspection, including retained original and new snapshots.

## Operating the implementation

With the normal local API running and private access enabled:

```powershell
.venv/Scripts/python.exe scripts/collect_meta.py --rebuild --set 19
```

This command uses saved source lobbies. It does not collect games or invoke the model. New ordinary collections also materialize v2 automatically. Starting/restarting the API does neither. Missing retained input produces an explicit error and preserves the previous published reference.

The actual CLI command was checked after publication: it returned the same snapshot, counts and original computed/source-game timestamps in 338 ms, without rematerializing. The first full rebuild and this idempotent read are distinct measurements.

Use Coach questions about an observed composition's item alternatives, unit variations, synergy tiers, final contention or risk. The assistant must obtain the exact composition key when the question targets a specific core; a trait-only filter can span several cores. Historical answers keep their original text/prompt. New real-model wording, strategic correctness and consistent tool selection still need explicit review; this milestone makes no real-model quality score claim.
