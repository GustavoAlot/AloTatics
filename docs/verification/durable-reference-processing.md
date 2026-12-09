# Durable reference processing — verification on 2026-12-08

Implemented scope: [ADR 0017](../decisions/0017-durable-reference-processing.md). This prepares the private application for larger explicitly authorized collections. It is not a regional-scale, public-inference or real-model quality certification.

## Automated checks

- API: **400 tests passed**; three live PostgreSQL tests skipped locally because no server was configured. This includes an actual subprocess/launcher/drill regression. The new optional test exercises real reference filters/JSON statistics, job claims and shared pacing when `TEST_DATABASE_URL` is provided. Existing CI supplies an ephemeral pgvector PostgreSQL service; no remote run is claimed.
- Ruff lint/format and strict mypy passed. Backend feature/architecture boundary tests passed within the API suite.
- Web: ESLint, TypeScript, Prettier, 55 tests and production build passed. No player-facing operation/configuration screen was added.
- The existing 56 credential-free orchestration/retrieval/guardrail cases passed. They do not measure the new real-model answer quality. Six manual meta challenge cases were added to the existing review dataset; no new Google inference or semantic score is claimed.
- Targeted regressions cover symmetric unit support, shared common-name resolution, three-record build filtering, metadata availability, both trend sort directions, actual declared numeric values, source retention, a pinned turn across publication, disk moments versus the prior oracle, queue/claim/recovery/cancellation and shared connections/leases.

## Isolated measurements

Commands, each in a fresh process and temporary database:

```powershell
.venv/Scripts/python.exe scripts/benchmark_meta.py --games 1000 --output .artifacts/benchmarks/reference-1000.json
.venv/Scripts/python.exe scripts/benchmark_meta.py --games 10000 --output .artifacts/benchmarks/reference-10000.json
```

| Owned synthetic workload | 1,000 games | 10,000 games |
| --- | ---: | ---: |
| Final boards | 8,000 | 80,000 |
| Calculation, including input creation/hash | 6.216 s | 70.791 s |
| Publication | 0.675 s | 0.727 s |
| Five reference queries | 0.021 s | 0.016 s |
| Total measured workload | 7.342 s | 71.776 s |
| Peak whole-process working set, Windows API | 103.35 MiB | 104.32 MiB |
| Group/window rows | 9,585 | 9,585 |
| Scratch database | 6.23 MiB | 7.27 MiB |
| Published database | 15.73 MiB | 19.75 MiB |

Environment: local Windows, Python 3.14.6, SQLite, no provider requests. Both workloads use eight units/board, 24 distinct unit IDs and 12 item IDs with deterministic repeated combinations. The stable group cardinality is deliberate and **not representative of all real game variation**. This demonstrates bounded behavior for the stated workload; neither memory usage nor runtime can be extrapolated to an entire server. The benchmark explicitly permits 300 seconds; normal collection defaults were not raised to make it pass. Values were measured before the catalog hash was added to snapshot identity; that metadata change does not alter the accumulation/publication workload, and the timings were not regenerated or invented afterward.

## Actual saved-data worker drill

Verified backup: `.artifacts/backups/before-worker-live-20261208.db`, with the existing hash/manifest backup utility. The earlier pre-migration backup is also retained. A new output database was created; the worker ran as a separate actual Python process with Riot/Google credentials blank and all live flags disabled. The source backup/application database was not modified by the drill.

```powershell
.venv/Scripts/python.exe scripts/verify_meta_worker.py --source .artifacts/backups/before-worker-live-20261208.db --output .artifacts/validation/reference-worker-verified.db
```

The first verification attempt exposed an incorrect table name in the verification script after the worker had completed successfully. The script was corrected; `--verify-existing` then verified that completed drill without issuing another job. A prior launcher attempt also exposed a string/Path mismatch in worker-only logging configuration; it was fixed before successful execution. Neither failure contacted a provider or changed the source database.

Actual successful worker metadata: 487 games, 3,896 boards, 147,511 group/window rows, 41,040 ms to rebuild/publish. The comparison streamed every group key, four original counters and parsed statistical details against the previous materializer: all equal. A SQL set difference over every original column of all 21 source tables found no lost/changed original rows in the rebuilt copy. The separate data-verification pass took 15.337 seconds. This comparison is a correctness check with a real stored cohort, not a general capacity benchmark or new acquisition.

The application's private local mode was switched to `META_EXECUTION_MODE=worker`; the API and one worker were restarted. Health/readiness and deterministic reference HTTP queries are exercised separately from inference. Normal Riot/AI quotas and acquisition caps remain unchanged. The web still runs independently. Restarting an idle worker does not collect or generate anything.

The first in-use database rebuild reached its previous 60-second deadline under concurrent local load and paused safely. Source lobbies and the previous published reference remained available; this is not counted as a successful rebuild. The normal application compute deadline was adjusted to 120 seconds, independently from all provider quotas. The worker and API require restart after configuration changes. This observed limit reinforces that capacity must be measured for the real dataset and current machine load.

After both processes loaded the final configuration, a new explicit queued rebuild completed on the actual application database: **34,386 ms**, the same 487 games / 3,896 boards / 147,511 group/window rows, materialization version 3. `/health/ready` returned schema `0009`; private capacity reported worker mode and 120 seconds. All five exercised reference views returned HTTP 200 with saved results. The 60-second paused job remains in the operational history rather than being rewritten as a success.

A final read-only set-difference audit on the application database confirmed preservation of the preexisting values from all 21 backup tables and zero foreign-key violations. Generation/embedding execution and personal player/match counts were unchanged. API and web both returned HTTP 200. No new collection, inference or embeddings were performed during this milestone.

## Limits still requiring evidence

Live PostgreSQL execution, representative high-cardinality workloads beyond this saved cohort, actual higher-key acquisition throughput, broad real-model semantic review, continuous regional collection, multiple API owners and public access are unverified. More data does not supply unavailable cost/item classifications, historical player ranks, rerolls, economy or positioning by round. A complete corpus/metadata review and real answer assessment remain necessary before stronger strategic claims.
