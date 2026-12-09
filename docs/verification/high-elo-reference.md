# High-elo reference verification — 2026-12-07

Implementation and methodology: [ADR 0015](../decisions/0015-high-elo-reference.md). This record distinguishes credential-free checks, real acquisition and model quality. It does not claim 1,000 captured games merely because that is the configured target.

## Implemented checks

The existing database was backed up consistently before migration `0008` to an ignored `before-high-elo-*` backup with a manifest. Migration adds four meta-owned tables; the shared schema is now `0008`. Original personal, conversation, analysis and knowledge records are not rewritten by the collector.

Credential-free tests cover acquisition/game deduplication, private identity exclusion, actual HTTP wire contracts, per-attempt request reservations, controlled provider failures, persistent pause/resume, explicit budgets, matched trend denominators, version/cost filtering, failed acquisition rollback without cursor advancement, atomic publication preserving prior results and Coach/diagnostic use of saved reference groups. The existing suites remain separate from semantic evaluation of real generated advice.

Final credential-free validation: **320 API tests passed, two optional PostgreSQL skips**, **55 frontend tests passed**, and **56/56 offline evaluation cases** passed. Ruff lint/format, strict mypy (103 app files), ESLint, TypeScript and the production web build passed. No live PostgreSQL, hosted operation or browser visual interaction is represented as verified. No Gemini generation or embedding was performed for this milestone.

## Operation

The API must already run locally with its private Riot integration and local key configured. The key is never passed on the command line. Commands operate through fixed loopback APIs:

```powershell
.\.venv\Scripts\python.exe scripts/collect_meta.py --set 19 --target 1000 --seeds 30 --days 7 --wait
.\.venv\Scripts\python.exe scripts/collect_meta.py --status
.\.venv\Scripts\python.exe scripts/collect_meta.py --pause RUN_UUID
.\.venv\Scripts\python.exe scripts/collect_meta.py --resume RUN_UUID --wait
```

An explicit numeric `--patch` filters exactly that returned version; without it, versions are materialized separately and unknown versions remain labeled unknown. The default maximum is 1,500 HTTP attempts per run, at most three 100-game history pages per seed and 1,000 accepted games. Cached lobbies do not require another detail request. Requests still observe the shared Riot pacing/headers and retries. Ctrl+C stops CLI polling, not the API's background task; use `--pause` to stop collection.

`GET /api/internal/meta/collection` reads progress. POST collection/start, pause and resume are explicit local-only operations. `POST /api/internal/meta/query?set_number=19` with a validated `MetaQuery` reads existing SQL aggregates; it performs no collection or model request. No collector screen is added to player navigation.

## Scope limits

The ranking initially returned an empty Challenger league with omitted queue metadata. The corrected adapter accepts empty ladders and selects highest-LP seeds across the three authorized high tiers. The first live checkpoint is retained, including failed/interrupted attempts and acquired lobbies; a subsequent collection can reuse those lobbies. No request reservations are refunded.

This is a private BR observational reference. It cannot certify the global meta, reconstruct round decisions, prove item causality or identify named archetypes from a simple core grouping. Reference snapshots can outlive raw lobby retention; private lineage records source hashes/game keys, not original external response bodies or opponent identities. A provider/model outage remains independent of whether these summaries are available.

## Actual private acquisition and measurements

The final collection selected **eight available high-tier seeds**, not the requested maximum of thirty. Their bounded paginated histories yielded **488 distinct candidates** in the seven-day window. **487 ranked Set 19 games were accepted, one was ineligible**, and one reference snapshot was published from **3,896 final boards**. The target remains at most 1,000; no missing games were fabricated or filled with older sets. The run completed after exhausting the selected candidate histories.

An earlier checkpoint retained 148 acquired lobbies while the pagination implementation was loaded. The final run reused those 148, reserved 354 HTTP attempts and completed in **466,304 ms** (about 7 minutes 46 seconds), including acquisition, publication and reused data. Earlier attempts/checkpoints and their reservations remain. These are actual run measurements, not a universal acquisition benchmark or a claim of 354 total requests across all development attempts.

Python aggregation of the 487-game sample produced **42,624 materialized group/window rows in 1,070 ms**. Publication time is separate from that aggregation measurement. Five subsequent local HTTP queries through explicit `127.0.0.1` for composition popularity, champion/build/item outcomes and trends completed in **12.51–23.47 ms**, each returning three eligible groups. Initial `localhost` tool calls took about two seconds each, including connection/resolution overhead; those results are retained and are not described as SQL processing time. This is a bounded local sample, not a guarantee for larger volumes or hosting.

The database contains 487 meta lobbies, two operational checkpoints, one snapshot and 42,624 group rows. SQLite integrity is `ok` and there are no foreign-key violations. Byte/value comparison against the pre-migration backup found **zero missing or modified original rows** across all twelve original data tables, including 161 personal matches, 49 turns, 125 generation executions, seven analyses and the knowledge/vector/cache records. Overall main database file size at inspection was 37,928,960 bytes; it includes the existing application data and SQL indexes, unlike the earlier compact-payload-only estimate.

All observed game versions lacked a numeric patch. The reference reports `patch_known=false` and does not guess a patch from dates or assets. The cost-4 query correctly returned no evidence because no exact patch-compatible unit-cost reference was available. Unknown raw version buckets can include unidentified balance changes; they are not proof that all games share a confirmed patch.

Ignored local evidence: `.artifacts/reviews/high-elo-live-20261207.json` and `high-elo-preservation-20261207.json`. The player UI receives a small server-owned notice only when a generated answer uses the reference: actual sample, set, patch availability, calculation date and staleness. It exposes no source game IDs, algorithm IDs, tool traces or private reasoning. New model prompts are Coach `3.5.0` and Diagnostics `2.2.0`; live strategic answer quality remains unverified while provider availability is unresolved.

Final local HTTP checks passed for API readiness (`0008`), completed collection state and Coach/Insights pages. Restart restored the usual development launcher and did not resume/replay any collection request; the completed run remained at 354 reserved attempts. The explicitly authorized local session cap remains 50 and the global generation cap remains 100. A separate provider-forbidden local context check confirmed that an actual Set 19 personal diagnostic includes the 487-game reference within the configured 16,000-character total context budget (8,317 payload characters before retrieval). No generation/embedding call was made by that check.
