# AloTactics tasks

Current scope: **Phase 5 local implementation complete; public release remains a separately approved gate**. Updated: 2026-11-27 (America/Sao_Paulo). Phase 6 is backlog, not automatically started.

## Phase 0 — Foundation

- [x] Inspect empty workspace and available tools.
- [x] Verify current Next.js requirements and stable packages against official sources/registries.
- [x] Initialize local Git repository on `main`; do not configure a remote or push.
- [x] Create npm workspace with independent Next.js and FastAPI apps.
- [x] Implement Portuguese landing, overview shell, settings and honest planned-feature states.
- [x] Add responsive graphite/purple visual identity and accessible navigation.
- [x] Add typed `/health`, validated environment configuration, explicit CORS and safe HTTP errors.
- [x] Add local environment examples and credential/build/cache ignore rules.
- [x] Finish dependency locks and local run scripts; verify installed Python pins and `pip check`.
- [x] Verify backend unit/integration tests (19 passed, no warnings), Ruff lint/format and strict mypy.
- [x] Verify frontend ESLint, TypeScript, Prettier and production build.
- [x] Verify real local HTTP connectivity in production and development; record browser limitations.
- [x] Configure credential-free GitHub Actions checks (execution on GitHub requires a later push).
- [x] Complete README, architecture decision, learning notes and interview preparation.
- [x] Record actual verification outcomes; Phase 0 implementation complete, visual QA pending.

### Verification follow-up

- [ ] When a browser is available, inspect landing/overview/settings on desktop/mobile, keyboard navigation, loading/disconnected states and refresh; capture real screenshots only after this review.
- [ ] Execute the configured Ubuntu/Python 3.12/3.14 GitHub Actions matrix after an explicitly authorized push.
- [ ] Execute Docker/PostgreSQL locally when available; the configured PostgreSQL integration test is skipped without TEST_DATABASE_URL.

These checks are unverified limitations. The owner configured Riot/Gemini keys locally in their phases; no remote, commit, push, deployment, billing setup or paid service was configured.

## Phase 1 — TFT data

- [x] Verify official account/match/league endpoints, routing, queue constants and current policy. Preserve identifiers; defer static assets rather than guess paths/rights.
- [x] Define normalized player/match contracts and `MatchDataProvider` protocol; validate web responses with Zod.
- [x] Add two visibly fictional historical demo profiles with 20/50 authored matches; no random dashboard filler.
- [x] Add SQLAlchemy/Alembic migration, local SQLite persistence, PostgreSQL driver/schema/Compose and optional real PostgreSQL test. Live PostgreSQL remains the follow-up above.
- [x] Implement deterministic metrics, scope-safe dominant-trait grouping, frequency counts and honest period/sample comparison.
- [x] Add dashboard, history/detail, loading/errors, sample-size/queue/set/patch filters and private Riot form.
- [x] Implement backend-only key, account resolution, match normalization and optional current ranking with correct host classes.
- [x] Add short sync cache, only-new-detail imports, composite uniqueness, atomic batches, timeout, pacing, bounded transient retries/jitter and Retry-After cooldowns.
- [x] Verify credential-free unit/integration cases: 58 passed, 1 skipped locally (no PostgreSQL server).
- [x] Validate real official access with the owner's locally configured key: 20 match snapshots saved; repeat sync downloaded 0 new details; rank snapshot available.
- [x] Pass ESLint/TypeScript/production build/Prettier, Ruff/mypy/pip checks, actual HTTP smoke and frontend Zod validation of real/demo responses.
- [x] Update README, architecture, ADR 0002, data learning lesson, interview notes and Phase 1 verification record.

Phase 1 introduced no model calls. Its snapshots and deterministic metrics now supply the Phase 2 diagnostic; no match/statistics rule was delegated to the LLM.

## Phase 2 — Structured diagnostics

- [x] Verify official SDK/model/schema support and documented free-tier/privacy terms. Example model: gemini-3.5-flash-lite; no model ID default in Python and no programmatic billing-tier claim.
- [x] Add official SDK adapter, narrow provider protocol, versioned instruction and Pydantic diagnostic schema; disable tools, automatic function calling and hidden retries.
- [x] Build a bounded evidence catalog excluding player identifiers, rank and timestamps; validate known references/URLs and cap confidence conservatively by sample size.
- [x] Persist validated reports and safe per-request execution metadata in Alembic migration 0002.
- [x] Add explicit generation, cache/context identity, stale report state, persistent 24-hour reservation budget/cooldown, output/time/context limits and last-valid-report preservation.
- [x] Activate Insights with separate findings, hypotheses, recommendations, study plan, evidence references and actual execution metadata; maintain honest no-key behavior.
- [x] Verify mocked workflow and actual SDK HTTP serialization/errors without credentials: total suite 86 passed, 1 skipped locally (PostgreSQL).
- [x] Validate one authorized real Gemini diagnostic using 20 fictional demo matches; repeat call used cache. No real Riot history sent during the live test.
- [x] Pass strict mypy, Ruff, pip consistency, ESLint, TypeScript and production build; HTTP smoke and frontend Zod accepted the actual saved report.
- [x] Add practical LLM/prompt/structured-output lessons, ADR 0003, verification and interview notes.

Phase 2 limits remain: no general semantic correctness proof/calibrated probabilities; browser interaction QA remains pending; no public multi-worker authorization/budget coordination. Its single-call diagnostic is preserved alongside the Phase 3 coach below.

## Phase 3 — Coach and tool calling

- [x] Persist player-scoped conversations/turns in migration 0003, pin filters/set, bound recent successful context and expose memory inclusion counts.
- [x] Declare four read-only data tools plus terminal answer contract; validate arguments, enforce fixed profile/filter scope and record sanitized actual results.
- [x] Add bounded native loop, forced terminal step, per-call/turn/tool/context limits and shared persistent budget/lock with Insights; no SDK automatic dispatch/retries.
- [x] Make sends idempotent with request UUIDs, preserve earlier history on failures and recover interrupted turns without replaying model requests.
- [x] Activate /coach with saved conversations, explicit questions, evidence links, tool JSON, per-step metadata, privacy notice and no-key/failure states.
- [x] Verify full credential-free suite: 116 passed, 1 PostgreSQL skip; Ruff/mypy, web lint/types/build/format passed.
- [x] Run 10/10 offline native-call replay evaluations against actual demo tools; configure the eval command in CI without claiming remote execution/model quality.
- [x] Validate actual Gemini demo tool loop and saved-answer idempotency. Fix the tool-result role; spot-check output metrics and refine exercise instructions. Final prompt 1.0.2 was not live-generated after the shared budget reached 10/10.
- [x] Add ADR 0004, practical tool-calling/context lessons, interview examples, architecture, README and Phase 3 verification.

At the Phase 3 gate: browser QA remained unavailable and no RAG was implemented yet. The initial 10-call limit was exhausted; the owner subsequently changed `.env` to 100 and the API was reloaded to apply it. Phase 4 preserves that configured generation limit. Broad semantic/injection-resistance guarantees remain unclaimed; no billing, publication or remote push occurred.

## Phase 4 — Knowledge/RAG

- [x] Curate five Portuguese documents with attribution, authorization basis, source kind, review date and scope: four owned methodology notes and one short official historical summary.
- [x] Add versioned paragraph chunking, content/metadata hashes, official SDK embedding adapter, strict vector validation and environment-selected model/dimensions.
- [x] Persist knowledge vectors, query cache and actual embedding metadata in migration 0004; implement exact SQLite cosine and PostgreSQL pgvector ranking. Compose/CI use pgvector; live PostgreSQL remains pending.
- [x] Add explicit incremental/atomic indexing, bounded cached queries, separate persisted embedding budget/cooldown, private routes and graceful unavailable states.
- [x] Enforce category/set/patch and model/dimension/hash compatibility before ranking; unknown/unretrieved citations cannot become source URLs.
- [x] Activate /knowledge and extend Coach with search_knowledge and server-resolved citations; preserve prior conversation compatibility and generation budgets.
- [x] Verify 140 credential-free tests passed, 2 PostgreSQL tests skipped; Ruff/mypy, web lint/types/build passed. HTTP smoke and actual saved RAG output passed Zod/source checks.
- [x] Validate real Gemini corpus embeddings and 8/8 live retrieval cases; save actual public vectors and run 8/8 offline regressions plus existing 10/10 coach replays.
- [x] Validate a real source-backed Coach answer using only the demo; repeated request reused the saved turn. No personal Riot history sent during validation.
- [x] Add ADR 0005, embedding/vector-search/RAG lessons, architecture, README, interview examples and Phase 4 verification.

Known limits: the base is five short documents, not current-meta coverage; thresholds and corpus are not broadly calibrated. Browser visual/interaction QA, live PostgreSQL/pgvector and remote CI remain unverified. No global tooling, paid hosting, billing setup, public deployment or remote push was introduced.

## Phase 5 — Quality and publication preparation

- [x] Implement local-only Lab: real generation/embedding history, quotas/release times, bounded tool/retrieval traces and actual persisted eval results; no private text or reasoning in aggregates.
- [x] Add 12 controlled guardrail cases and one offline runner combining 10 Coach replays, 8 recorded-vector retrieval cases and these 12 cases; persist only actual results.
- [x] Add hashed anonymous-session generation caps across model steps/restarts and bounded request-body reception; preserve global/embedding quotas, context/output/tool limits and cache/idempotency behavior.
- [x] Add migration 0005 and verify 151 tests passed, 2 PostgreSQL skips; lint/types/build, private HTTP smoke and actual Zod parsing passed.
- [x] Prepare explicit fixture-only production configuration: no provider keys/live flags, no private DB/activity, cached fixed lookups, recorded real demo answer and read-only public content.
- [x] Mark Lab/knowledge controls/settings as internal; public mode shows a clearly recorded Coach example and support texts. Add implemented-behavior privacy page.
- [x] Verify public candidate over local HTTP; private/live routes blocked, no new provider calls during this phase.
- [x] Review official hosting/free-tier and policy docs; record sources, limits, failures and unresolved manual approval/registration/hosting gates without claiming legal approval.
- [x] Prepare render blueprint, isolated DB/launcher/check scripts and allowlist/hash source artifact for owner review; no push, deploy, billing or external submission.
- [x] Add ADR 0006, practical observability/evaluation/deployment lessons, architecture, verification and interview examples.
- [ ] Public release gate: owner approval of exact candidate and external actions, Riot registration/policy resolution, browser visual/keyboard/responsive QA, actual hosted CORS/TLS/smoke, current account quotas; live PostgreSQL if selected. No public release requested or performed by this phase.

## Player-facing UI refresh — after Phase 5

- [x] Replace repeated provider/profile forms with one shared header search using full Riot ID, demo/saved dropdown options, deduplication and keyboard controls.
- [x] Keep overview/history/Coach/Insights navigation; remove development/phase/study messaging and retire Lab/settings frontend routes. Keep source links read-only and internal operations in backend/API/docs.
- [x] Clean game identifier prefixes and camel-case names only at presentation; preserve canonical data and calculations.
- [x] Hide Insights evidence/execution/training-plan panels and Coach execution/tool metadata; preserve stored analysis, evidence, sources, traces, quotas and idempotent retries.
- [x] Preserve explicit generation, labeled demos, privacy links, scoped saved reports and stale notices. Disable shared profile/filter controls during generation.
- [x] Verify 151 API tests passed, 2 optional PostgreSQL skips; frontend lint/types/build and direct search/name assertions passed. Updated HTTP smoke passed with one shared combobox and retired-route 404 checks.
- [x] Update README, architecture, interview notes and verification record; no new provider calls, dependency changes, publication or push. Earlier Phase 5 archive predates this refresh.
- [ ] Verify rendered desktop/mobile layout and dropdown keyboard/click behavior when the supported browser is available (runtime unavailable; empty browser discovery).

See `docs/verification/player-ui.md`. Final ESLint, Prettier, TypeScript, production build, Ruff lint/format and strict mypy passed after the last UI edits. Actual saved demo/real responses passed Zod; four profile options were deduplicated, 44 labels formatted and a saved report's evidence/execution remained intact, with no provider calls.

## Engineering review — 2026-12-04

- [x] Review database/migrations, application boundaries, data normalization/statistics, AI/RAG, logs, local/public guards, tests and CI against a senior engineering rubric. Report: `docs/reviews/2026-12-04-engineering-review.md`.
- [x] Inspect the live DB read-only: integrity ok, revision 0005, no schema drift, no current FK violations or invalid checked payloads/projections/references. Compare stored metrics against independent SQL: 36 checks, no differences.
- [x] Reproduce SQLite orphan acceptance, non-atomic diagnostic publication and interrupted-diagnostic recovery gaps in isolated memory databases using a simulated provider. No real player data changed or external provider calls made.
- [x] Re-run API tests (152 passed, 2 optional PostgreSQL skips), 30 offline evaluations, Ruff/format/mypy, web lint/types/build/Prettier; all executed checks passed. Save actual eval output only in ignored `.artifacts/engineering-review-evals.json`.
- [x] F1: enable SQLite foreign-key enforcement per connection and add negative integrity tests.
- [x] F2: make validated diagnosis publication/final execution state atomic and test injected persistence failure.
- [x] F3: reconcile cancelled/interrupted standalone diagnoses without replaying calls or refunding reservations.
- [x] F4: add local input lineage sufficient to reconstruct historical report metrics while keeping identity out of model context/logs.
- [x] F5: configure retained, correlated, redacted local logging and verify an isolated backup restoration. Hosted retention requires operator configuration.
- [x] F6: review private exclusions and establish this milestone's initial local Git baseline; no push/publication authorized.
- [ ] Separate readiness gates: real-browser visual/behavioral/E2E checks, live PostgreSQL/pgvector, hosted verification and anonymous public live access/policy/consumption design. Committed DOM behavior tests now exist; they do not replace browser QA. The historical review did not authorize a release.

## Reliability hardening — 2026-12-04

- [x] Implement and regress F1–F5, including cancellation at reservation/provider/publication boundaries, legacy-safe migration `0006`, new acquisition metadata and exact recent/previous input manifests.
- [x] Enforce one API owner per database using OS/advisory leases; add schema readiness, cleanup-safe lifespan, occupied-port preflight and a live demo verifier using the existing API rather than a competing app.
- [x] Preserve actual DB contents: 6 profiles, 130 snapshots, 36 executions, 4 reports, 7 conversations and 14 turns. Integrity/FK checks passed. Upgrade a separate `0005` backup clone and compare every legacy column/row: preserved; zero ORM schema drift.
- [x] Create/verify a private SQLite backup and restore it to a new path with matching checksum/schema/row checks. Existing database was never replaced; off-machine retention and PostgreSQL drill remain pending.
- [x] Add 17 Vitest/jsdom frontend cases for shared search/dropdown and presentation, pin local test dependencies, and run them in credential-free CI configuration.
- [x] Run 164 API tests (2 optional PostgreSQL skips), 17 frontend tests and 30 offline evaluations; Ruff/format/mypy, ESLint/types/Prettier/build and pip dependency checks passed.
- [x] Patch the observed npm `cross-spawn` advisory with a targeted compatible lock update; npm audit reports zero known vulnerabilities at check time. No Python advisory audit or penetration test claimed.
- [x] Exercise the isolated production-mode API and built web over local HTTP, with private/live routes blocked and no real provider calls. Stop only temporary preview processes; normal app remains on 3000/8000.
- [x] Prepare both native web/API processes in review-only hosting configuration. Add ADR 0007, operation/recovery runbook, actual verification, integrity/audit lesson and interview examples.
- [x] Keep the owner's no-login/signup intent explicit. Public live inference remains a separate design/approval gate; no publication, remote push, paid services or external submission.

See `docs/verification/hardening.md` and `docs/deployment/operations.md`. Real browser rendering/E2E remains unavailable in the supported runtime; live PostgreSQL, hosted operation and remote CI are unverified.

## Feature-oriented modular monolith — 2026-12-04

- [x] Map Centrocone's feature organization read-only and refactor the existing AloTactics backend/frontend around implemented feature ownership with internal layers; preserve the monorepo and the no-login player UI.
- [x] Separate shared generation accounting/ports/contracts from diagnostic reports; share HTTP policy without router-to-router imports and move common helpers out of provider/feature files.
- [x] Move ORM declarations into owning features and register all ten tables centrally, preserving one engine/database and the atomic report/execution transaction. No schema migration or compatibility forwarding copies.
- [x] Colocate frontend views, feature APIs, Zod contracts and CSS; extract shared transport/formatting and independent scope controls; keep routing composition in App Router.
- [x] Add backend layer/cycle/model-registration regressions, frontend import-cycle regression and ESLint dependency restrictions. Fix the observed Windows startup-port timeout with a bind probe and a real occupied/free port test.
- [x] Verify 174 API passes with 2 optional PostgreSQL skips, 18 frontend passes and 30 offline evaluations; Ruff/format/mypy, ESLint/types/Prettier and production build passed.
- [x] Compare OpenAPI exactly: same 16 paths and 49 schemas. Compare every existing DB row before smoke: preserved. ORM metadata has zero schema drift, revision remains `0006`.
- [x] Restart the normal local API and pass private app smoke plus isolated public-fixture HTTP checks, without live Riot/Gemini calls. Preserve normal frontend and no-login/private/public boundaries.
- [x] Update ADR 0008, architecture/code map, actual verification, learning guides and interview preparation. No publication, remote push, paid service or external submission.

See `docs/verification/feature-modules.md`. Real browser rendering/E2E, live PostgreSQL, hosted operation, remote CI and anonymous public live inference remain separate gates.

## Official game portraits and icons — 2026-12-04

- [x] Verify actual official Data Dragon contracts/releases, including archived legacy exports and the new square champion icons; use no unverified third-party artwork.
- [x] Add a frontend-only game-assets feature with seven reviewed Portuguese catalog snapshots, provenance/hashes, explicit offline-checked refresh pipeline and lazy typed loading for sets 13/15/16/18/19.
- [x] Resolve exact/uniquely cased IDs within the requested set, preserve authored demo alias isolation and canonical observations; unknown/ambiguous/unavailable assets retain readable fallbacks.
- [x] Apply champion portraits/stars to every observed final unit in history; add trait/champion/named-item images to match detail and overview while preserving metrics, filters and links.
- [x] Configure restricted Next.js image optimization, reserved dimensions, keyboard/tooltips/Escape and image/import-failure fallback; update privacy disclosure for official image fetching.
- [x] Verify 182 API tests (2 optional PostgreSQL skips), 26 frontend tests, Ruff/format/mypy, web lint/types/format/build and offline metadata validation; no new dependencies.
- [x] Verify 21 official CDN image samples and two actual local optimized-image responses, plus local app HTTP smoke. No live Riot match lookup or AI/embedding call used.
- [x] Update ADR 0009, architecture, README, actual verification and interview notes; no database migration, publication or remote push.
- [ ] Real-browser desktop/mobile/visual interaction QA: supported browser selection reports unavailable and discovery list is empty. DOM and HTTP checks passed; unknown scopes and missing official assets remain explicit fallbacks.

See `docs/verification/game-assets.md`. The reviewed catalog requires explicit updates; it is not universal historical/current-meta coverage.

## Player readability and unavailable versions — 2026-12-04

- [x] Inspect saved version fields read-only: unavailable patch values preserve the raw client version. Do not guess/backfill a patch from asset metadata, dates or current release.
- [x] Add shared presentation-only numeric patch handling; clean history, details, overview and Coach/prose. Hide useless patch controls/comparisons while preserving opaque selected filter values and underlying evidence/grouping.
- [x] Increase shared typography scale, use native system fonts/tabular numbers, improve graphite contrast and card/filter hierarchy, and simplify repeated headings/notices/counts. Preserve demo, privacy, sample/filter context and comparison caveats.
- [x] Verify 37 frontend cases, lint/types/format/build and updated local HTTP smoke; Python lint/format passed, no backend application/migration change or real provider call.
- [x] Record cause, implemented behavior and limitations in `docs/verification/readability.md`; update README and interview notes. No publication or remote push.
- [ ] Real-browser visual/mobile review remains pending: browser selection unavailable, discovery empty. Source/DOM/HTTP checks are documented separately.

## Phase 6 — Later

### Operational follow-up — 2026-12-04

- [x] Investigate Gemini connection failures using read-only execution records: two failed calls returned `ai_provider_unavailable` before receiving a model response. AI/key/model configuration is present. Do not attribute this transport error to the Riot key or infer a quota failure.
- [x] Confirm HTTPS reachability and validate the configured Gemini key/model with official SDK model metadata, outside the tool environment's network restriction. The metadata check sent no generation/embedding/player text.
- [x] Initial restart did not resolve the owner's retry. Process inventory found an API tree left from November 27 and an orphan reload worker still serving port 8000. Stop confirmed project trees/workers (native taskkill was needed where Stop-Process failed), start one unrestricted local API and verify its listener/health. Preserve database contents and quota reservations.
- [x] Add bounded backend-only transport exception type/OS/TLS-code logging and provider HTTP status logging. Never log raw exception messages, credentials, URLs or prompt contents; mocked SDK tests verify privacy and one-attempt behavior.
- [x] Verify a real, noncached diagnosis through the running API using only the already authorized fictional demo: HTTP 200, validated/saved report, actual model `gemini-3.5-flash-lite`, 3,957 ms, supplied usage 2,026 input / 1,205 output / 3,231 total tokens. Failed attempts remain counted. No personal match history or new embeddings sent.
- [x] Owner confirmed the chat worked after final process cleanup and a page reload. Final credential-free regression: 152 passed, 2 PostgreSQL skips; Ruff lint/format and strict mypy passed. Read-only checks confirmed API health and the saved successful demo report. The exact exception behind the original discarded transport failures was not recorded; no specific DNS/TLS/firewall cause is claimed.

- [ ] Evaluate screenshot analysis, LangGraph, advanced observability, MCP, composition lab, stronger auth and approved public Riot access independently.
