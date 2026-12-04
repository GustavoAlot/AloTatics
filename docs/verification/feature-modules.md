# Feature-oriented refactor — 2026-12-04

Scope: reorganize the existing application as a modular monolith, following the feature-ownership principle inspected in Centrocone. Preserve the player UI, HTTP/data contracts, private/public guards, quotas, atomic publication and no-login workflow. The reference project was read only; no code/dependencies were copied from it.

## Implemented

Backend features own their schemas, ORM declarations, repositories, orchestration, routes and prompts/tools where applicable. Shared generation accounting no longer belongs to diagnostic report persistence. Provider contracts are independent of adapters. Shared access policy no longer lives in another feature's router; core helpers no longer depend on feature schemas/providers. One metadata registry preserves the same SQL database and transactions.

Frontend features own their views, API calls, Zod contracts and styles. Common validated HTTP transport, health/execution contracts, formatting and shared UI remain separate. App Router files compose features. Formatting/filter controls were extracted from the full dashboard component. Existing URLs, DOM behavior and global CSS order remain intact; no new navigation or technical player screen was added.

No empty service/repository folders, forwarding copies, microservice, agent framework, dependency, login flow or database migration was added. See [ADR 0008](../decisions/0008-feature-modules.md) and [code map](../architecture/code-organization.md).

## Actual checks

- Backend pytest: **174 passed, 2 skipped**. The optional live PostgreSQL/pgvector tests remain skipped without a server. Ten new cases cover architecture direction/cycles/layers/ORM registration and actual occupied/free port detection; earlier 164 behavior/failure tests remain passing.
- Ruff lint/format and strict mypy: passed. Application source type check covers 80 files.
- Frontend: **18 tests passed in three files**, including runtime import-cycle detection and the existing 17 behavior/presentation cases. ESLint enforces shared-to-feature and feature-to-route restrictions. TypeScript, Prettier and production Next build passed.
- Offline suites: **30/30**, exit code 0: 10 Coach replays, 8 recorded-vector retrieval cases, 12 controlled HTTP/guardrail cases. Output is ignored `.artifacts/feature-modules-evals.json`; no `--save` into the owner's DB.
- Exact pre/post OpenAPI comparison: **identical**, with **16 paths and 49 schemas**. Private snapshots are `.artifacts/module-refactor-openapi-before.json`; the equality check did not require serializing any player data.
- SQLAlchemy/Alembic metadata comparison against the real SQLite database: **zero schema drift**, same ten application tables and revision `0006`.
- Private local smoke: passed page/assets, retired-route 404s, one shared profile control, fixture sync, deterministic metrics/match details, diagnostic state, saved conversations and knowledge status. No model/embedding/Riot request made.
- Isolated production-mode public API: passed read-only fixture/recorded-example checks and private/live endpoint denial after the refactor.

## Data and runtime preservation

A new pre-refactor backup was created at `.artifacts/backups/before-feature-modules-20261204.db` with its verified manifest. Before live smoke, every row/column in every table (including schema revision) was compared with that snapshot: **identical**. No schema migration or historical hash rewrite was necessary. Existing profiles, matches, reports, conversations, quotas and embeddings remain in the owner's database.

Live smoke intentionally performs a fixture sync, which can update its synchronization timestamp; it does not replace saved snapshots or count new inference. This is separate from the exact pre-smoke preservation check. Source movement changes source/cache fingerprints: saved reports may be stale without triggering another model call automatically.

Only the confirmed local API tree was stopped for source movement, after confirming no active generation reservations. Normal API/web were verified on 8000/3000 after restart. The existing frontend process was preserved. Startup port detection originally depended on a loopback connection timing out on an unused port; the observed failure was corrected using a short-lived bind probe with Windows exclusive ownership, with a real socket regression test.

Windows PowerShell initially marked an evaluation command failed because its native stderr logs were redirected as error records. Re-running through Python subprocess redirection recorded exit code 0 and all 30 actual cases passing. No evaluation failure was relabeled or hidden.

## Limits

This is code ownership and dependency improvement. It is not proof of distributed scaling, broad semantic AI quality, load/security testing, live PostgreSQL compatibility or hosted deployment. Browser visual/responsive/E2E QA remains unavailable in the supported runtime; DOM and HTTP checks do not replace it. Remote CI was not run. Public live Riot/AI remains blocked, and the no-login product intent is preserved.

No real provider calls, new package installation, remote push, public deployment, billing or external submission occurred during this refactor. Prior review/verification documents retain their historical layouts and results; current learning/architecture guides point to the feature owners.
