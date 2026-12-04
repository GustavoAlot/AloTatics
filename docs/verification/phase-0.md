# Phase 0 verification

Date: 2026-11-26, America/Sao_Paulo.

## Environment

- Windows / PowerShell 5.1
- Node.js 24.18.0; npm 11.16.0
- Python 3.14.6; isolated repository `.venv`
- Git 2.55.0
- Docker and uv unavailable; neither is required by this milestone

## Executed checks

| Check | Actual result |
| --- | --- |
| Backend pytest | 19 passed; final run has no deprecation warnings |
| Ruff lint | Passed after formatting fixes |
| mypy strict on API application | Passed, 6 source files |
| Frontend ESLint | Passed after named PostCSS configuration export |
| Frontend TypeScript / generated route types | Passed |
| Next.js production build | Passed; `/`, `/overview`, `/settings`, not-found and icon routes generated |
| Local server startup | Next.js production and development servers both started; `python scripts/dev_api.py` also started the API with reload on loopback |
| Actual HTTP smoke checks | Passed against both production and development: three Portuguese pages, SVG icon, web 404, `/health` response, CORS and request ID |
| Formatting | Prettier and Ruff format checks passed; smoke script formatted after the first format finding |
| Dependency consistency | `pip check` passed; offline pip dry-run accepted all 30 pinned packages as already installed |
| Git ignore rules | Confirmed root `.env`, web `.env.local`, virtualenv, node_modules and npm cache ignored; examples remain visible to Git |
| Git scope | Initialized `main`; no remote configured, no commit/push/publication |

## Test scope

The 19 backend cases cover the liveness contract and OpenAPI, unique server IDs, no-key configuration, environment/dotenv behavior, rejection of unsupported connected mode, six invalid CORS origins, allowed/disallowed origins, preflight behavior, safe 404/500 responses and validation input redaction. No API credentials or provider calls are used.

`scripts/smoke.py` checks actual page responses/content/language, icon serving, web 404 and the API contract/CORS/header. It does not execute browser JavaScript or verify interactive/visual behavior.

## Explicitly unverified

- Browser interaction, rendering screenshots, mobile/responsive visual QA, keyboard walkthrough and actual browser-side health transitions. The available browser runtime returned “No browser is available”; its browser list was empty. No screenshots are fabricated.
- GitHub Actions/Ubuntu/Python 3.12 matrix execution: workflow configured, no remote push authorized/performed.
- Docker, hosting, external Riot/Gemini calls, database integration and AI evaluations: not part of the implemented milestone.

## Observed fixes

- Switched from unsupported ESLint 9 to the current stable release; lint passes.
- Updated TestClient's dev transport to HTTPX2 after verifying the installed and official Starlette code; removed the deprecated HTTPX fallback and reran tests without warnings.
- Corrected lint/formatting findings and kept safe-error CORS coverage.
- Verified the documented API launcher and `npm run dev`, in addition to the production server. Next.js generated its frontend-specific `AGENTS.md` with current-version documentation guidance.

See the [interview notes](../learning/14-interview-preparation.md) for the explanation of these decisions.
