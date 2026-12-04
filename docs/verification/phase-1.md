# Phase 1 verification

Date: 2026-11-27, America/Sao_Paulo. Windows, Python 3.14.6, Node 24.18.0.

## Executed evidence

| Check | Observed result |
| --- | --- |
| Pytest | 58 passed, 1 skipped: live PostgreSQL test server not configured |
| Ruff lint/format | Passed for API, migrations, tests and scripts |
| Strict mypy | Passed for 20 application source files |
| pip consistency | No broken requirements; Python dependency snapshot regenerated |
| Frontend ESLint, route types, TypeScript | Passed |
| Prettier | Passed |
| Next.js production build | Passed: landing, overview, settings, history and dynamic match detail route |
| Live official Riot validation | 20 matches synchronized and persisted using the owner's locally configured key; corrected Riot ID lookup succeeded |
| Real incremental follow-up | 0 new details downloaded; 20 snapshots retained; optional platform ranking returned a snapshot |
| Frontend runtime contracts | Actual demo response and cached real response parsed through the frontend Zod schemas; health/config also parsed |
| HTTP smoke | Passed pages, generated CSS/JS, icon, 404, health/CORS/request ID, demo POST, persisted metrics and detail API/page |
| Migrations | File SQLite roundtrip/reopen/idempotence passed; explicit migration script executed successfully |
| PostgreSQL schema | DDL compilation passed; live PostgreSQL execution not verified locally |
| Privacy | Root env/database/web env ignored; actual local Riot key absent from all versionable project files; credentials excluded from public configuration/errors |

The one-off Node contract check imported the owned TypeScript schema directly; Node emitted a module-format autodetection warning, unrelated to the successful schema validations or Next.js runtime.

## Scope of tests

Backend cases cover prior health/security contracts plus normalized observations, canonical/legacy queue fields, invalid/missing participant data, arithmetic/empty denominators, sample windows, set/patch/queue separation, source and match ownership, cache/incremental sync, uniqueness, atomic failed batches, file persistence, upstream auth/404/429/5xx/timeout failures, Retry-After/cooldown, no-key mode, excluded secrets, production restrictions and local/Host/origin guards. Core tests use no real credentials or external requests.

Real access was explicitly authorized by the owner and used only a key from ignored local configuration. No key, raw Riot response, PUUID, private match export or personal performance table was added to documentation. Initial account lookup returned 404 until the owner corrected the Riot ID; this was handled without fabricating fallback data.

Existing user servers on ports 3000 and 8000 were preserved. Isolated temporary HTTP verification used web port 3001 and API port 8001; the smoke Origin override exercised the actual configured port-3000 CORS origin. This does not claim a browser execution on the alternate port.

## Not verified / not implemented

- Supported browser discovery returned no browser, so rendering, keyboard, responsive layouts and interactive refresh/form/filter behavior require manual/browser QA. HTTP and schema checks do not replace it. No screenshots were fabricated.
- PostgreSQL/Docker runtime and remote GitHub Actions: configured but not executed here. The optional live PostgreSQL test is skipped locally; CI defines an ephemeral PostgreSQL service for it.
- No public deployment, push, account registration, paid service or billing action.
- No LLM, tool-calling agent, RAG, embeddings or AI eval results. Those remain subsequent phases.
