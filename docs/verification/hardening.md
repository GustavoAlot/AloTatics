# Reliability hardening — 2026-12-04

Scope: follow up the [senior engineering review](../reviews/2026-12-04-engineering-review.md), preserve the working no-login player app and prepare reviewable deployment/operation. This record supersedes the review's pending implementation status, not its historical observations. Nothing was pushed, published, provisioned or submitted externally.

## Changes exercised

| Review finding | Implemented correction | Verification |
| --- | --- | --- |
| F1 — SQLite foreign keys disabled | Per-connection foreign keys and busy timeout; report/execution SQL relationship in migration `0006` | Negative orphan insert rejected; separate pooled connections and reopened engine enforce FK |
| F2 — Non-atomic diagnostic publication | Validated report and final successful execution commit together; safe publication failure retains previous report and actual usage | Injected insert failure, rollback, one provider attempt, quota/usage retained |
| F3 — Interrupted diagnosis remains running | Settled reservation/publication cancellation, safe provider interruption, startup recovery for generation/embedding/turns | Cancel during provider, reservation and publication; restart recovery without model replay |
| F4 — Insufficient input lineage | Exact private recent/previous snapshot manifests, canonical hashes, source/prompt/schema/context hashes and new acquisition metadata | Later imports preserve report audit; tampered snapshot detected; old metadata remains unknown |
| F5 — Volatile uncorrelated logs/no restore drill | Request/execution UTC JSON events, bounded local file rotation, safe provider failures; nonoverwriting backup/restore tooling | Correlation/redaction/rotation tests and actual private SQLite restoration drill |
| F6 — No local source baseline | Reviewed ignored private paths, source credential scan and initial local Git commit for this milestone | No remote configured/action; baseline contains source/docs/locks/tests, no runtime data or secrets |

Additional controls: one API owner per DB (Windows OS lock exercised across processes), readiness/schema checks, cleanup-safe lifespan, guarded development startup, safe existing-API demo verifier, native API/web hosting template and frontend DOM behavioral regressions. The anonymous/no-login product intent is documented; public live AI is not enabled by this milestone.

## Actual local results

Windows, Node 24.18.0, Python 3.14.6:

- API: **164 passed, 2 skipped** (`pytest apps/api`, 166 collected). Skips are the optional live PostgreSQL persistence and pgvector tests; no PostgreSQL server is configured.
- Ruff lint and format: passed, 94 Python files formatted. Strict mypy: passed, 55 application source files. `pip check`: no broken requirements.
- Web: **17 tests passed in two files**, using Vitest/jsdom/Testing Library. Cases cover demo/saved dropdown deduplication, saved selection without syncing, explicit trimmed lookup, invalid input, keyboard selection, busy-state locking, public-demo restrictions and display-only identifier formatting.
- ESLint, TypeScript, Prettier and production Next build: passed. DOM tests do not execute a real browser engine or replace responsive/visual/E2E checks.
- Offline evaluations: **30/30** (10 native Coach replays, 8 recorded-real-vector retrieval cases, 12 controlled HTTP/guardrail cases). Output is ignored `.artifacts/hardening-evals.json`; no `--save` into the owner's database.
- Local isolated public API: `scripts/check_public_demo.py` passed fixture reads/recorded example/fixed cached lookup and private/live denial. Readiness returned revision `0006`. Production web preview returned HTTP 200 for landing/overview/history/Insights/Coach/privacy, with configured security headers.
- Existing private API readiness: HTTP 200, revision `0006`; existing web on port 3000: HTTP 200. Temporary preview processes on 8101/3100 were stopped, preserving the owner's normal servers. The final production build uses normal local web configuration again.

The regression suite and this milestone's HTTP checks made **no real Riot, Gemini generation or embedding calls**. Earlier live demo checks remain separately recorded in their phase/operational evidence. Metadata and saved reports were not rewritten to claim new live validation.

## Existing database and restoration

Actual `.artifacts/alotactics.db` after migration: SQLite integrity `ok`, zero foreign-key violations, schema `0006`. Counts remain **6 profiles, 130 selected-participant match snapshots, 36 AI executions, 4 reports, 7 conversations, 14 turns, 5 knowledge chunks, 7 embedding executions, 6 query vectors and 1 evaluation run**.

A separate clone of the pre-hardening `0005` backup was upgraded to `0006`. Every preexisting column/row value was compared before/after: preserved. Report execution links were backfilled, all FK checks passed, and Alembic metadata comparison found zero schema drift. Old acquisition/lineage nulls were deliberately not fabricated.

Actual private artifacts, excluded from Git/source packages:

- Pre-change snapshot: `.artifacts/backups/before-hardening-20261204T130401Z.db`.
- Verified backup + manifest: `.artifacts/backups/hardening-20261204-reviewed.db`.
- Restore drill + manifest: `.artifacts/backups/hardening-20261204-restore-drill.db`.
- Isolated upgrade clone: `.artifacts/backups/migration-preservation-0006.db`.
- Aggregate preservation/integrity result: `.artifacts/hardening-data-verification.json`.

Backup creation, restore to a new path and verification returned `ok`. No live file was replaced. This is one local recovery drill; an off-machine retention schedule, automated backups and PostgreSQL restoration are not established by it. See [operations](../deployment/operations.md).

## Dependency and source checks

The npm dependency audit found a critical development dependency advisory in `cross-spawn@7.0.6`. A targeted compatible lock update selected `7.1.0`; the subsequent npm audit reported **zero known vulnerabilities** at check time. Primary advisory records: [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m), [GHSA-m6qr-m48x-3xhh](https://github.com/advisories/GHSA-m6qr-m48x-3xhh). This is not a Python advisory audit, penetration test or guarantee against future advisories.

Before staging, the candidate source files were checked against actual local configured secrets in memory and credential-shaped patterns; no matches. `.env`, web `.env.local`, `.artifacts`, `.venv`, node_modules, build outputs and logs remain ignored. Test credentials are explicit fake/ephemeral fixtures. Git contains a local baseline only; no remote push or external workflow execution took place.

## Limits and next gates

The supported browser runtime still returns `No browser is available`. Visual/mobile/focus/real-engine JavaScript QA remains pending despite passing committed DOM tests and HTTP smoke. Live PostgreSQL/pgvector/advisory locking, Linux/Python matrix/remote CI and hosted CORS/TLS/account limits are unverified. `render.yaml` is a preparation artifact, not a successful platform validation/deployment.

One API instance is an enforced operational boundary. Global/session quotas are not distributed protection or login. Historical snapshot hashes are change detection, not tamper-proof audit signatures; old acquisitions cannot be reconstructed. Structured validation/reference checks do not prove semantic advice accuracy. Broad real-model evaluation/load/security tests remain separate work.

Future anonymous public lookup/analysis requires approved provider access and a reviewed privacy/audience/access/abuse design, without introducing mandatory signup by assumption. The current production fixture mode continues to block all live/private endpoints. No publication or provider billing change was performed.
