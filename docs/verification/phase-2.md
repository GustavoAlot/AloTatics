# Phase 2 verification

Date: 2026-11-27, America/Sao_Paulo. Windows, Node 24.18.0, Python 3.14.6, Google Gen AI SDK 3.6.1.

## Executed checks

| Check | Actual result |
| --- | --- |
| Pytest | 86 passed, 1 skipped: live PostgreSQL server not configured |
| Strict mypy | Passed, 31 application source files |
| Ruff lint/format | Passed after formatting/import fixes |
| pip check | No broken requirements; dependency snapshot includes the official SDK |
| Frontend ESLint / TypeScript | Passed |
| Production build | Passed, including `/insights` and existing routes |
| Real Gemini generation | Authorized demo-only call succeeded with `gemini-3.5-flash-lite`; output validated, references checked and report saved |
| Cache follow-up | Same demo request returned the original report with `cached=true`; no second model call |
| Frontend runtime schema | Actual saved Gemini report, configuration and health parsed by Zod; every cited evidence ID belonged to its returned catalog |
| HTTP smoke | Pages/assets/CORS/data checks passed, plus Insights and read-only diagnostic state; no inference performed by smoke |
| Formatting/privacy checks | Prettier/Ruff format passed; both configured backend keys absent from versionable source files and browser build assets |
| Browser QA | Not available: supported runtime reported no browser. Visual/keyboard/interactive behavior remains unverified |

## Live measurement (one execution, not a benchmark)

The owner configured a key locally, confirmed a free-tier project and authorized testing only the fictional demo profile. No real Riot performance history was sent by this live check.

- Source: demo; 20 fictional historical matches; 16 evidence entries.
- Requested and returned model: `gemini-3.5-flash-lite`.
- Input tokens reported: 2026; output tokens: 1159; total tokens: 3185.
- Thinking-token count: not provided, stored as null.
- Measured generation/validation latency: 4539 ms.
- Output included referenced strengths/observations/hypotheses, one recommendation and a study exercise.
- Spot-checking the demo report against the catalog found the cited group/patch numbers consistent in that output. This is not a broad factual-accuracy score.

The repeat command returned the same saved usage and latency, describing the original generation rather than new consumption. No financial charge estimate is asserted.

## Test scope

New tests cover model-bound identity exclusion, bounded context, stable/cache-invalidating fingerprints, Pydantic/reference/URL validation, confidence caps, persisted reports and request budgets, quota cooldown, provider failures, timeout, blocked/truncated outputs, stale reports, no-key degradation, private client/Host/Origin guards and hidden settings inputs on validation errors.

SDK adapter tests execute the actual Google library with HTTPX2 mock transport. They check the Google host, header-only key, response schema, no tools, output cap, supplied metadata, sanitized status failures and one physical attempt. Core tests use no external calls/real credentials.

Existing user servers on ports 3000/8000 were preserved. Isolated HTTP verification used 3001/8001 with the smoke Origin override matching the configured browser origin; it does not claim a real browser integration on those alternate ports.

## Still unverified or deferred

- Browser rendering, mobile layout, keyboard/focus flow, clicks/forms and evidence-anchor interaction.
- Actual PostgreSQL/Docker and remote CI matrix; workflow is configured, no remote push performed.
- Real-player Gemini inference (only fictional demo inference was authorized/tested in this session).
- Dedicated coaching-quality evaluations, broad semantic grounding/injection robustness, distributed quota enforcement and public authentication.
- Chat, tool calling, RAG, embeddings, public hosting and the full AI Lab.

No credential, raw provider response/private match export, billing setup, remote publication or account registration was committed/performed.
