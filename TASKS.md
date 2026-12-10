# AloTactics tasks

## Riot website ownership verification — 2026-12-10

- [x] Read the owner's production-key verification screenshot and the installed Next.js public-folder guide. Add `apps/web/public/riot.txt` with only the public ownership challenge: 36 ASCII bytes, no BOM/newline. This is a public verification marker, not an API key; live integration flags and provider credentials remain untouched.
- [x] Publish the initial marker as `a9bb59b` and verify HTTP 200, plain text and 36 bytes. That check matched the initial transcription, not a successful portal verification: the owner subsequently supplied portal text identifying `4cc2` where the file contained `4ce2`.
- [x] Correct the public marker to the latest pasted portal challenge (`4cc2`) and publish through the authorized Git/Vercel workflow, retaining exactly 36 ASCII bytes without BOM or whitespace. No provider configuration or application logic changes.
- [ ] Owner retries Verify URL after the corrected marker is deployed. File availability alone does not establish Riot verification, approval or production access.

## Public dashboard HTTP 422 — 2026-12-09

- [x] Reproduce the browser query locally and on the hosted API: omitted defaults return 200/20 matches, but explicit `limit` or `queue_id` return 422. Identify numeric `Literal` validation before query-string integer conversion; preserve saved data and public/private boundaries.
- [x] Parse numeric dashboard filters as integers and explicitly enforce the supported limits/queues, matching private-route behavior. Add a failing-then-passing HTTP regression for browser-serialized values, set/patch/queue isolation, supported limits and malformed/unsupported filters.
- [x] Extend the GET-only deployment verifier to send the browser's default filters, exercise all six limit/queue pairs, a returned set/patch and actual match detail. Retain existing privacy/mode/CORS checks; do not claim this executes browser JavaScript.
- [x] Pass the full API regression (476 passed, three optional PostgreSQL skips), all 70 web tests, Ruff lint/format, strict mypy and Git whitespace checks. Deliver a scoped fix commit; no frontend source, artifact/data refresh or provider calls are involved.
- [x] On 2026-12-10, after the owner's Render redeploy, pass the revised hosted verifier: seven dashboard filter checks, returned match detail, 69 stored matches, 556 reference games, two examples/seven answers, exact CORS, private-route protection and all five HTML pages. Render rollout is verified by these reads; rendered browser/mobile/keyboard QA remains separate.

## Provider constraints and personal motivation — 2026-12-09

- [x] Add the owner's stated passion for TFT/statistics and software/AI learning motivation to both READMEs, without inventing biography, rank or qualifications.
- [x] Make Riot key/rate/use restrictions and the bounded collection method explicit. Explain exercised growth paths while preserving unverified regional-scale capacity and absent source telemetry.
- [x] Identify Gemini free-tier development, configurable model selection and provider quotas; distinguish access tier from model quality, evidence quality, local budgets and temporary provider failure. Preserve the recorded-only public boundary.
- [x] Pass Prettier, 52 distinct relative-target checks across both languages, reference/command/heading parity, credential-pattern and Git whitespace checks. Deliver the documentation follow-up separately through the authorized native Git workflow. No provider settings, generation/embedding calls or quotas are changed.

## Bilingual portfolio README — 2026-12-09

- [x] Replace the accumulated English milestone log with a coherent project introduction and add `README.pt-BR.md` with matching scope and reciprocal language links. Preserve English as the default technical entry point.
- [x] Explain portfolio purpose, the public recorded/private interactive distinction, exact published sample/report dates, curated conversation selection and statistical/AI/hosting/privacy limitations before implementation details.
- [x] Describe the implemented modular monolith, deterministic metrics, bounded tools, scoped RAG, persistence/audit and immutable publication; retain runnable credential-free setup/check commands and links to detailed guides instead of duplicating milestone history.
- [x] Validate both READMEs with Prettier, 60 relative-link checks, reciprocal language navigation, identical reference targets, four matching command blocks and matching heading hierarchy. Pass Git whitespace checks and review factual parity; keep application code unchanged. Deliver the documentation as its own commit through the already authorized native Git workflow.
- [x] Add the owner's actual Vercel address and repeat the combined GET-only deployment verifier after the owner configures Render's exact `WEB_ORIGIN`: readiness, public mode, CORS, read-only/private boundaries, saved data and all five web pages pass. Record HTTP scope without claiming browser execution or new semantic-quality measurements.

## Free deployment preparation and main publication — 2026-12-09

- [x] Prepare a three-file public ZIP (31,201,909 bytes) and SHA-256 sidecar; keep the private DB, keys, backups and binary archive out of source history. Install the actual pinned archive with the real Render build script.
- [x] Add bounded public GitHub-release download, strict archive extraction, outer/inner checksum verification and cache validation. Reject traversal, extra private files, credentials in URLs, unapproved hosts and modified cache manifests.
- [x] Replace the old two-service fixture blueprint with one explicit Render Free read-only API and Vercel Hobby frontend configuration. Add a validated public frontend build and exact-origin CORS setup; no hosted DB, disk, worker, provider key or paid resource is configured.
- [x] Add a bounded cancellable readiness stage for the free API's cold startup; refuse a private/wrong service before profile queries. Keep normal local mode and generation/sync retry behavior unchanged.
- [x] Pass 474 API tests (3 optional PostgreSQL skips), all 70 web tests, lint/type/format checks and a production build. Run the GET-only deployment verifier against the actually installed archive: 556 reference games, 69 stored matches, two examples/seven answers, blocked private routes and exact CORS. Add bounded server shutdown and a direct-child fallback after a Windows teardown timed out; the resumed production-preview check exits successfully and releases both preview ports.
- [x] Audit 427 source files and the four existing Git commits for credential patterns; none found. Owner confirms `GustavoAlot/AloTatics` and local Git/VS Code publication on `main`; do not use the differently authenticated ChatGPT GitHub integration.
- [x] Create responsibility-separated local implementation commits for data/statistics, grounded AI, web UI, read-only portfolio and deployment, followed by the documentation/verification commit. Configure only this repository's confirmed GustavoAlot noreply identity and `origin=https://github.com/GustavoAlot/AloTatics.git`, branch `main`. No force push or global credential/account change.
- [x] Push all six responsibility-separated commits to `origin/main` through native Git as the confirmed owner. Verify remote head `40ae231` and the completed successful GitHub Actions run; preserve the original history without force push.
- [x] Publish `portfolio-data-v1` with the reviewed ZIP and checksum sidecar; verify GitHub asset sizes/digests. Diagnose the initial Render HTTP 404: authenticated source cloning did not make the private Release anonymously downloadable.
- [x] After the owner makes the repository public, verify the anonymous asset download, SHA-256 and a clean installation. A pre-existing local cache permission error is isolated; preserve existing files and use a new temporary directory. No broad Git credentials are persisted in a host.
- [x] Owner creates the Render/Vercel services and supplies their actual origins. Guide the missing Vercel environment/Node settings and exact Render CORS configuration; the final GET-only hosted verifier passes with 556 games, 69 saved matches, two examples/seven answers and all five pages.
- [ ] Complete manual rendered browser/mobile/keyboard QA. Passing hosted HTTP checks does not establish browser behavior or Riot registration/approval.


## Recorded real-data portfolio preview — 2026-12-09

- [x] Attempt a new bounded Set 19 high-elo collection (1,000 games, 50 seeds, 2,000 requests). Resolve the initial sandbox timeout with network-enabled execution; record rejection of the existing and owner-supplied keys. Verify the worker reads the updated ignored `.env`. Leave the run paused and preserve the previous 556-game reference; no fresh data is claimed.
- [x] Attempt one requested fresh diagnostic for FOUR vakio#br1. Evidence validation rejected the result; preserve/export the last valid 30-game report from December 5 with its original scope/date.
- [x] Create a verified private DB backup and a separate allowlisted public artifact: one profile, 69 saved matches with remapped IDs, two excerpts/seven original saved answers, and 175,054 aggregate rows for 556 games/4,448 boards. Omit 11 failed/insufficient/recovery turns from the projection only; retain all private originals.
- [x] Add a provider-free read-only portfolio factory, strict projections, SHA-256 manifest validation, aggregate-table/scope checks and immutable public SQLite reads. Keep private routes/guards and the existing fixture candidate intact. Export reads include committed private WAL data.
- [x] Add clear portfolio limitations/source dates, saved-statistics exploration, recorded Coach instructions/examples, fixed-scope recorded Insights and updated privacy text. Disable fresh profile sync and generation controls in this candidate.
- [x] Provide one supervised local production-preview command on 3001/8001 with isolated build output, occupied-port refusal, HTTP-check mode and Ctrl+C / `q` + Enter controls. Verify real production HTTP, absent private routes, child-exit cleanup and automatic check-mode shutdown without affecting 3000/8000.
- [x] Final regression: 460 API tests passed (three optional PostgreSQL skips), all 64 web tests, ESLint, TypeScript, production preview build, Ruff lint/format and strict mypy. Real preview also verifies the served client API URL, absence of credential markers, and `q` + Enter shutdown. No visual browser pass is claimed.
- [ ] Refresh the reference with a working Riot key and export a NEW reviewed candidate; the current key was rejected.
- [ ] Obtain a valid new diagnostic if desired; the attempted new response did not pass evidence validation.
- [ ] Complete owner UI/text review, rendered browser QA and Riot registration/policy resolution. Source/artifact publication and hosted HTTP checks are recorded in the deployment follow-up above; the 269 MiB aggregate file remains outside source Git history.


## Visible conversation player — 2026-12-09

- [x] Display the selected player's Riot ID and region in the Coach conversation header, including before history loads. Keep demo/real labels accurate while loading and explain that switching profiles opens that player's conversations.
- [x] Preserve the existing immutable conversation/player binding, player-scoped routes and keyed session reset. No identity added to model context, database migration or saved-history rewrite.
- [x] Add three UI regressions for profile switching, scoped sends, draft reset and late history/answer isolation. Pass all 60 web tests, ESLint, TypeScript and production build, plus the existing backend cross-profile privacy test. No live provider calls were made; browser visual confirmation remains unverified.


## Slow-roll knowledge and candidate queries — 2026-12-09

- [x] Research official Riot examples and curate the owner's explanation into two scoped notes: cost/level/three-star targets, mixed-cost carries/tanks and a historical official principle. Preserve the original 20-document recorded-vector baseline and add three explicit lexical evaluation cases.
- [x] Add `strategy=reroll` to existing build queries: explicit cost 1–3, three stars and at least three item records; reject conflicting filters. Return candidates rather than claim a proven economy/rolling history. No new collection, materialization or migration.
- [x] Coach 3.11 directs concept + candidate retrieval and supports verified integer star references. Numeric fallback filters explicit reroll requests and explains incompatible general evidence instead of listing cost-four compositions; source group indices remain intact.
- [x] Pass 453 API tests (3 optional PostgreSQL skips), 59 offline cases, Ruff lint/format and strict mypy. Full reroll native replay fits the owner's 48,000-character budget; the existing generic 24,000-character regressions still pass.
- [x] Explicitly index three pending chunks in one successful real embedding batch: 23/23 ready. Two real semantic searches retrieve the new notes; read-only saved-reference queries return eligible Seraphine/Jax/Neeko builds. Replay the owner's saved failure without rewriting it; unrelated composition names are omitted. No live text generation was performed.
- [ ] Review the wording of a new real Coach answer; offline native replays and real retrieval do not prove generation quality.


## Local testing call quotas — 2026-12-09

- [x] At the owner's request, set ignored local `.env` to 500 generation calls/session and 1,000 global calls in 24 hours. Extend both validated configuration ceilings to 1,000 while preserving defaults, reservations, cooldowns, context/output budgets and private/public access policies.
- [x] Verify the existing API reloaded both quotas via read-only `/api/lab`: 50 actual reservations retained, 950 global and at least 450 session calls remaining at verification. No provider calls, database resets or additional server process.
- [x] Add an owned quota regression above the old 100-call ceiling: prior failed reservations remain counted, a two-step Coach turn succeeds, and both new caps still block before extra provider calls. Pass 49 quota/provider/Coach tests plus Ruff lint/format and strict mypy.
- [x] Complete backend regression: 444 passed, 3 optional PostgreSQL skips. Live provider quota/availability is not changed or tested by this local configuration update.


## Local Coach context budget — 2026-12-09

- [x] At the owner's request, set ignored root `.env` `COACH_MAX_CONTEXT_CHARS=48000`; preserve the 24,000-character default, call quotas, output-token limits and saved conversations. Document the supported local override in README.
- [x] Trigger the existing development API's source watcher without changing source contents or launching another server. Confirm a fresh worker under the same reloader and readiness/schema `0009`; fresh Settings resolves 48,000.
- [x] Pass 34 Coach/context tests with isolated settings; no live Google/Riot requests were made. A new real AP answer remains unverified.


## Champion-cost answer delivery — 2026-12-08

- [x] Add explicit catalog `cost` to scoped numeric facts/claims, render it as an integer and reject missing/invalid values without inferring from stars or rarity.
- [x] Include verified cost in numeric-failure delivery; preserve current-turn evidence, canonical claims and provider-call budgets. Coach 3.10.1 directs short cost answers through the existing champion query.
- [x] Add Jinx native success/fallback cases and cost-boundary regressions. Replay the owner's saved tool result read-only: cost 4 rendered/validated, fallback includes cost, zero live calls. Running API OpenAPI exposes the new cost metric.
- [x] Pass 61 targeted tests, 56 offline cases, Ruff lint/format and strict mypy.
- [x] Complete full backend regression: 443 passed, 3 optional PostgreSQL skips. New live Gemini answer quality remains separately unverified; send a new Coach question to exercise the updated flow.


## Player-facing spacing and tables — 2026-12-08

- [x] Add a scoped 24px top gap between Coach answer text and its statistical-reference notice; preserve the notice's existing internal padding and Insights spacing.

- [x] Screenshot follow-up: remove a later legacy `.match-context` rule that overrode the new padding with zero top/side gutters and an extra bottom margin. Consolidate header styles and add computed-style regressions against the complete player stylesheet for 24px/17px gutters. All 57 web tests passed; local HTTP confirms a single served context rule with the corrected padding. This verifies the cascade, not a browser visual pass.

- [x] Add consistent panel gutters and section gaps to Insights, including separation between findings and recommendations and natural wrapping of provenance labels.
- [x] Inset observed-pattern controls, sample text, table and ranking details; group champion/stars/items clearly and keep numeric columns readable with keyboard-accessible horizontal scrolling.
- [x] Separate match final statistics into their own padded panel, space profile context and responsive unit cards, and align trait names/counts/statuses. Keep history links, asset scopes and displayed data intact.
- [x] Pass web ESLint, TypeScript, 55 existing tests and production build; format changed files. No backend, collection or model calls involved.
- [ ] Visually confirm desktop/mobile layouts in a connected browser. Browser skill discovery returned no available browsers; no visual pass is claimed.


## Practical Coach semantics — 2026-12-08

- [x] Derive backend identities from reviewed source-hashed catalogs; preserve canonical observations and distinguish item names explicitly.
- [x] Add bounded, authored equipment-role and balance aggregates, preserving ties and the approximate v1 composition key. Add a labeled same-set static-cost fallback only for unknown match patches; reject explicit incompatible patches.
- [x] Extend the existing meta tool/prompt to use these views. Reject unsupported composition filters instead of returning misleading empty results.
- [x] Keep compatible RAG vectors useful with a partial index through scoped reciprocal rank fusion and content deduplication; preserve explicit incremental indexing and quotas.
- [x] Add owned-cohort regression cases, a ten-question manual acceptance set, ADR 0018 and a learning lesson.
- [x] Complete full regression (430 API tests, 3 optional PG skips; 55 web tests; 56 offline cases; lint/type/build), back up and rebuild the same 556-game reference into 175,054 rows. Read-only HTTP and integrity checks passed; original sources/conversations/prior snapshots preserved. See `docs/verification/semantic-mvp.md`.
- [ ] Review new real Gemini answers with the ten manual questions; offline checks do not prove conversational quality. The corpus remains explicitly partially indexed (20/21); scoped hybrid retrieval handles this without automatic document embedding.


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

## Curated coaching knowledge — 2026-12-04

- [x] Read the three owner-supplied Markdown guides, identify the repeated fundamentals file and consolidate repeated themes without copying raw transcripts into the repository.
- [x] Add 15 short editorial summaries with internal references, timestamp attribution, guide/unknown-patch caveats and a Set 19 economic example whose PBE origin does not prevent live retrieval (owner clarification); preserve five existing hashes and the chunk policy.
- [x] Add fundamentals/strategy categories and optional cross-category Coach search; keep scope server-owned, actual citations and existing quotas/cache. Fix null default argument persistence with a native-loop regression.
- [x] Explicitly index 20/20 actual Gemini chunks, pass 19 live retrieval cases and deliberately capture v2 real vectors; pass 41 credential-free offline cases.
- [x] Verify 191 API passes/2 optional PostgreSQL skips, 37 web passes, lint/format/types/build and local HTTP smoke. No dependency or migration.
- [x] Confirm real source-backed demo generation with prompt 2.1.0; manually identify an unsupported exercise and tighten the final prompt to 2.1.1. Keep upstream 503 attempts/usage in the private execution record.
- [x] Update curation inventory, ADR, architecture, README, learning/interview notes and actual verification. Insights still uses its existing match-evidence flow; no publication or remote push.
- [ ] Complete a successful real strategy-generation check with final prompt 2.1.1 and evaluate semantic coaching quality more broadly. The latest real attempt retrieved notes but Gemini returned HTTP 503 before a final answer; no success is claimed.

See `docs/verification/rag-curation.md` and `docs/knowledge/curation.md`.

### PBE applicability clarification

- [x] Remove the artificial PBE-only scope from the Set 19 economic example at the owner's request. Keep original text/numbers qualified and exact filters for truly patch-specific sources.
- [x] Verify the unchanged embedding input and existing real vector before metadata-only reindexing; preserve the failed fresh-embedding attempt and all quotas. API is active with 20/20 chunks.
- [x] Pass all 19 live retrieval cases, including live/unknown-patch positive cases, and deliberately recapture actual vectors. Update scope regressions and documentation.
- [ ] Local embedding quota is 20/20; uncached new queries await rolling renewal or an owner-approved limit change. No quota adjustment was made.

## Grounded Insights and controlled study — 2026-12-04

- [x] Add deterministic final-level/unit/item-record statistics and bounded final-board units/stars/items to diagnostic context, preserving identity exclusion, denominators and omission disclosure.
- [x] Inject the knowledge retrieval port into diagnostics; use at most one scoped query per uncached report, validate source IDs, persist actual retrieval/included-source records and provide a clear match-data-only fallback.
- [x] Include corpus/index/model/dimension/threshold identity in report caching; reserve before retrieval and settle the exact-context checkpoint under cancellation. Keep atomic publication, quotas and last-valid reports.
- [x] Version manifest v2 with retrieval while retaining v1 readers. Keep the same ten tables/revision `0006`; no migration or dependency.
- [x] Replace model-written structured exercises with eligible backend recipes/IDs in both diagnostics and Coach. Gate optional Coach exercises on explicit request; keep historical report/turn schemas compatible.
- [x] Version diagnostic prompt `2.0.0` and Coach `3.0.0`; verify 210 API passes with two optional PostgreSQL skips, 41 web passes, lint/format/types/build and 41 existing offline eval cases.
- [x] Add ten semantic-review questions, an explicit unscored rubric and a private review/comparison CLI bound to actual answer/question/context hashes and supplied execution metadata.
- [x] Exercise the review workflow on an actual prior demo response, explicitly labeled agent review: identify an unsupported task without inventing a new-model quality score or consuming new provider calls.
- [x] Update ADR 0010, architecture, current README, verification, learning and interview examples. Keep the player interface focused; no debug/evidence panel, publication or remote push.
- [x] Subsequent real-provider checks validated diagnostic `2.0.1` and Coach `3.0.2` on the fictional demo; see the 2026-12-05 resilience milestone below.
- [ ] A broader reviewed answer set remains pending; one explicit agent before/after comparison is not a benchmark.

See `docs/verification/coaching-quality.md` and `docs/learning/15-coaching-quality.md`.

## Retrieval resilience and official-source note — 2026-12-05

- [x] Normalize embedding query-cache equivalence conservatively; preserve 24-hour expiry, model/dimension isolation, 256-entry cap and exact legacy-key reuse without provider calls.
- [x] Choose diagnostic query units by actual equipped-item records, stars and distinct-board presence; retain bounds, server scope and identity exclusion without cost/carry inference.
- [x] Add a deterministic local lexical fallback over the same approved, scope-compatible current chunks, with explicit method/score/reason and preserved failure/quota accounting.
- [x] Research a primary Riot source and add a short original Set 19 unlock/Prismatic Quest note with provenance and explicit coverage limits; 21 notes are locally searchable.
- [x] Separate the 20-note recorded-real-vector baseline from the reviewed, hash-bound current lexical extension. Pass 47 offline cases without fabricating a vector or changing quotas.
- [x] Reproduce a real conceptual Coach failure caused by an unsolicited exercise choice; narrow the actual native terminal schema to eligible choices and remove the property for empty catalogs. Retain independent validation and actual-schema input lineage.
- [x] Pass real fictional-demo Coach `3.0.2` (cached semantic source, no unsolicited exercise) and diagnostic `2.0.1` (actual lexical retrieval under exhausted embedding quota). Keep the failed attempt and conservative reservations.
- [x] Review the new slow-roll answer explicitly as an agent and compare with the old answer of the same question, flagging changed context; do not infer a generalized quality score.
- [x] Verify 222 API passes with two PostgreSQL skips, 42 frontend passes, 47 offline cases, lint/format/types/build and local HTTP smoke. Update ADR 0011, architecture, README, verification and learning/interview examples.
- [ ] Explicitly index the new official note when normal embedding quota is available, then deliberately recapture/review the real-vector fixture and rerun retrieval evals. Current local/lexical coverage works; no vector is fabricated and quota remains unchanged.

See `docs/verification/retrieval-resilience.md` and `docs/learning/16-retrieval-resilience.md`. Broader semantic, browser visual/E2E, live PostgreSQL and hosted checks remain separate gates. No publication or remote push.

## Coach references and cooldown feedback — 2026-12-05

- [x] Inspect local saved failures without sending personal data: confirm evidence rejection after successful tools and a subsequent shared-interval rejection with no new model execution. Do not invent the discarded terminal arguments or exact historical rejection branch.
- [x] Rebuild native reference choices after every tool batch, exclude empty retrieval and distinguish current tool IDs from current passage IDs. Retain independent rejection and exact source-to-referenced-tool binding.
- [x] Version Coach prompt `3.1.0`; record actual context/schema hashes and character accounting per step. Add safe, server-owned rejection categories without logging invalid answers, questions or supplied IDs.
- [x] Replace the diagnosis-specific interval message, persist optional absolute retry deadlines and add a player-facing countdown. Preserve failed drafts, original deadlines on reload, UUID idempotency and manual-only retries; keep quotas/accounting unchanged.
- [x] Pass 227 backend tests (two PostgreSQL skips), 45 frontend tests, 47 offline eval cases, Ruff/format/mypy, ESLint/types/Prettier/build and local HTTP smoke.
- [x] Execute a bounded real fictional-demo check: Google accepted two native tool steps; the existing test-session 20-call budget blocked the final step. Preserve those actual attempts; no quota increase or new-session workaround.
- [x] Investigate the owner's subsequent browser retry: confirm two successful tool/model steps followed by Google HTTP 503 on the final step, saved as `ai_provider_unavailable`. Distinguish provider failure from an evidence rejection, transport failure or quota diagnosis; do not claim a global outage or replay personal data.
- [x] Update verification, architecture, current README, learning and interview examples. No dependency, migration, public capability, publication or remote push.
- [x] A later private review found a saved `3.1.0` answer, but it used the wrong sample. The subsequent `3.2.0` exact-window milestone below passed a real demo final answer with five-game coverage; broader semantic quality remains separate.

See `docs/verification/coach-references-and-cooldown.md`.

## Exact recent-match coaching — 2026-12-07

- [x] Fix the demonstrated five-game request using whole-conversation statistics: conservatively detect explicit recent-window intent and reduce only the current turn, preserving player/set/patch/queue and saved conversation filters.
- [x] Add one bounded read-only `get_recent_matches(count)` tool with Python metrics, final observations, formatted names and explicit omissions. Keep one snapshot read, canonical data, per-turn tool/context budgets and private exact lineage.
- [x] Require the exact batch and one unique structured note per returned game; reject global/single-game/wrong-count substitution, missing/duplicate/outside indices and full-grounding claims for partial windows. Render a deterministic sample/metrics recap for the player.
- [x] Extend the existing native provider port with server-owned eligible names. Keep full declarations and native IDs/signatures; independently enforce the selected scope and one batch per turn. No framework or automatic retry.
- [x] Pass 253 API tests with two optional PostgreSQL skips, 47 frontend tests, 55 offline cases, Ruff/format/mypy, ESLint/types/Prettier/build and local HTTP smoke.
- [x] Validate real fictional-demo Coach `3.2.0`: one actual five-game batch, two model steps, exact Python metrics and five ordinal observations. Preserve the first upstream HTTP 503 attempt and all reservations; no personal data/Riot request or quota/model change.
- [x] Record an explicit agent review of the actual demo output, including repetition and missing prose disclosure of omitted units; do not claim general semantic accuracy or a controlled before/after benchmark.
- [x] Update ADR 0012, current roadmap/README/architecture, actual verification and learning/interview examples. Existing tables/revision, private/public boundaries and recorded history remain intact.
- [ ] Improve broader strategic depth/omission explanation and evaluate more real reviewed answers. Multi-window language understanding, browser visual/E2E, live PostgreSQL and hosting remain separate work.

See `docs/verification/recent-match-window.md` and `docs/learning/17-scoped-coaching.md`.

## Observed final-board foundation — 2026-12-07

- [x] Implement the owner's explicit authorization for identity-free lobby captures from searched profiles only; no opponent tracking, additional demo opponents or history crawler.
- [x] Back up the real database before migration `0007`; add separate lobby and actual rank-observation tables, with atomic saves, source/game deduplication, 30-day/1,000-lobby retention and 200 rank observations per profile.
- [x] Preserve all original personal snapshots/hashes; refetch requested old games only to fill missing lobby captures. Retain available terminal fields on new selected snapshots and all captured boards, distinguishing missing from zero.
- [x] Compute champion/star/item multiset, roster/active-trait-tier and final-level outcome groups in Python. Separate source/set/patch/queue; count games and correlated board outcomes separately, disclose omissions and small samples.
- [x] Add private typed patterns/rank routes, a usable overview section, optional match final fields and essential privacy text. Public fixture mode skips private calls and rejects the new private activity.
- [x] Add bounded read-only `get_observed_patterns`, actual aggregate traces and private input digest; reject injected scope and empty-corpus grounding. Add bounded personal evidence to diagnostic `2.1.0` and version Coach `3.3.0`, preserving all existing budgets and one player dashboard per turn.
- [x] Review official Match/Data Dragon contracts and commit exact reviewed static cost/unlock metadata with provenance. Never derive cost from rarity/tier or substitute a known current patch for unknown history.
- [x] Pass 277 API tests (two PostgreSQL skips), 51 frontend tests, 55 offline cases, lint/format/types/build, reference-source comparison and actual local HTTP smoke. Browser connection discovery returned no available browser; visual interaction remains pending.
- [x] Verify a real private ten-game Riot sync: ten captured lobbies/eighty boards (nine ranked, one normal); one new personal match, no new generation/embedding. Optional rank yielded no usable snapshot. Compare all original match/turn/execution/analysis/knowledge rows with the backup and verify actual lobby hashes/identity exclusions.
- [x] Update ADR 0013, architecture, README, verification, learning and interview examples.
- [ ] Review strategic quality with additional explicitly authorized real-model outputs. Representative population sampling, named archetype classification, clustering-aware uncertainty, chosen augments/round telemetry, current-meta rankings and public live operation are not implemented by this milestone.

See `docs/verification/observed-patterns.md` and `docs/learning/18-observed-patterns.md`. No new dependency, quota reset, publication or remote push.

## Gemini transient service failure — 2026-12-07

- [x] Correlate the owner's latest failed Coach `3.3.0` turn with actual execution/log records: the first model step succeeded; the second received Google HTTP 503 in 917 ms. Distinguish this upstream response from transport, credential, model-selection and local-quota failures; do not claim a global outage or replay personal input.
- [x] Make the existing error message explicit about HTTP 503 and propagate Retry-After, with a 30-second fallback, into the existing persistent cooldown/countdown. Keep one SDK attempt, manual-only retries, the failed execution and all usage reservations.
- [x] Verify one real, already authorized fictional-demo Coach turn using `get_observed_patterns`: two successful model steps, actual model `gemini-3.5-flash-lite`, measured latencies 1,414 / 7,994 ms and supplied token totals 3,367 / 4,930. This proves that test completed; it does not establish permanent provider availability or the exact upstream cause of the earlier 503.
- [x] Add credential-free SDK/Coach regressions for supplied/missing/invalid delay headers, sanitized messages, one-attempt execution, persisted retry deadline and blocking without replay. No key/model/quota change, provider switch, publication or personal-data generation.

See `docs/verification/gemini-transient-503.md`.

## Coach context packing — 2026-12-07

- [x] Inspect the owner's latest conversation and conservative reservation records without replaying personal input. Confirm `coach_context_limit` after successful recent-match/retrieval tools, not exhausted response quota: 9/20 calls in that browser session and 15/100 globally at inspection; the preceding turn separately received Google HTTP 503.
- [x] Keep the existing 24,000-character/model-step/tool/usage bounds. Before each step, reclaim exactly duplicated scope limitations from native wire responses first, then whole oldest optional memory pairs when needed. Preserve the current question, every current board/passage, complete stored tool results and native call IDs/signatures.
- [x] Version Coach `3.3.1`, disclose scope-warning references/memory omissions and record actual per-step packing counts with actual context/schema hashes. Clarify irreducible context failure separately from daily quotas; preserve failed history and all counted reservations.
- [x] Add five credential-free regressions, including the same authored recent-five → three-source retrieval → finish flow failing without packing and succeeding with packing under unchanged limits. Verify full source/board preservation and actual step lineage.
- [x] Pass the full API suite (286 passes, two optional PostgreSQL skips), 55 offline cases, Ruff lint/format and strict mypy. No frontend or external-provider check is represented as new verification in this follow-up.
- [ ] Real provider availability and semantic quality remain separate from deterministic packing verification. This follow-up performs no Google request or personal replay, quota/model change, migration, publication or remote push.

See `docs/verification/coach-context-budget.md`.

## Conversational relevance and meta coverage — 2026-12-07

- [x] Read and explicitly review the owner's two saved meta questions: unsolicited five-game reports, evasive performance praise, second places described as wins and unsupported unit-cost language. Record actual failed relevance/grounding judgments privately, not an invented quality score.
- [x] Version Coach `3.4.0` / `3.4.1` around direct, proportional replies and follow-up clarification. Keep actual source/security/round-history constraints, but consolidate repeated instructions and expose the true absence of a current-meta benchmark separately from local statistics/curated guides.
- [x] Stop requiring per-game notes merely because the model read a batch. Preserve the exact requested-window coverage contract and backward-compatible historical reports. Add Python placement counts to new batches and remove rarity from model-facing single snapshots, preserving canonical stored data.
- [x] Put the answer before an optional recap in the UI and replace the misleading generic small-sample message with an evidence-coverage message. Keep the same four player functions and existing privacy boundaries.
- [x] Pass 291 API tests (two PostgreSQL skips), 52 frontend tests, 56 offline cases, Ruff/format/mypy, ESLint/typecheck/Prettier/build. Add regressions for conversational batches, follow-up memory, exact requested coverage, zero wins/three second places, canonical rarity preservation and answer-first rendering.
- [x] Perform bounded real fictional-demo checks under the existing session/quotas: preserve the first attempt's Google 503; two `3.4.0` turns and one `3.4.1` clarification then completed. Record actual steps, usage, sources and explicit agent reviews with remaining jargon, redundant retrieval and a methodological overstatement. No personal replay or model/key/quota change.
- [ ] Broader strategic depth, cleaner clarification routing, an authorized compatible current-meta reference and a controlled comparison of models remain unresolved. Do not present conversational relevance gains as perfect strategic/factual accuracy or a representative benchmark.

See `docs/verification/conversational-coach.md` and ADR 0014. No migration, new dependency, publication or remote push.

## Controlled Gemini investigation — 2026-12-07

- [x] Reproduce real Google HTTP 503 with fixed text/demo-only inputs, without replaying personal history. Compare schema, context, output cap and local-reference expansion; retain both failures and successes.
- [x] Add an explicit local-only named provider check outside the read-only Lab, sharing the diagnostic SDK client and normal inference lock, timeout, persistent quotas and cooldown. Reject arbitrary inputs/model/scope and remote/unlisted-origin calls. Log finite upstream status/categories without raw error text.
- [x] Use exactly ten additional reservations after explicit owner approval for session cap 20 → 30; keep global 100, then restore the original default 20 and verify it over HTTP. No refunds, replacement session, automatic retries, key/model change or billing activation.
- [x] Record thirteen total live checks: seven accepted checks and six Google 503 responses. The original diagnostic schema later succeeded unchanged; the final normal retrieval-inclusive diagnosis still failed. Do not claim a confirmed schema bug or a permanent fix.
- [x] Pass 306 API tests with two optional PostgreSQL skips, 56 offline cases, Ruff lint/format and strict mypy (93 app files). Update operations, verification, architecture and learning/interview records. No frontend, migration, dependency, public capability, publication or push change.
- [ ] Establish reliable normal diagnostic/Coach operation; the upstream/request-specific root cause remains unresolved. A broader repetition or separately authorized model comparison is not part of this exhausted technical-session budget.
- [x] Follow up on the owner's statistical-reference correction in the high-elo milestone below: Coach can query compatible published outcomes and no longer receives a blanket refusal instruction for lack of global meta coverage. Broader strategic answer quality remains separate.

See `docs/verification/gemini-controlled-checks.md`.

## Local session allowance and restart — 2026-12-07

- [x] At the owner's explicit request, set the ignored local `AI_SESSION_MAX_CALLS_PER_24H` to 50, preserving the global cap of 100 and all reservations. The code default remains 20; the earlier temporary investigation and restoration remain historical facts.
- [x] Stop only confirmed AloTactics process trees and restart API/web on loopback ports 8000/3000. Verify HTTP 200 for liveness/readiness, private metadata and the web page, one listener per port, active session cap 50 and 30 browser-session calls remaining at inspection. No Gemini generation/embedding request, data reset, publication or push.

## High-elo statistical reference — 2026-12-07

- [x] Implement explicit owner authorization for a private BR highest-LP cohort across Master/Grandmaster/Challenger, separate from searched profiles and without opponent-history expansion. Validate current Riot contracts, empty ladders and per-request budgets using the shared paced client.
- [x] Back up before migration `0008`; add durable checkpoints, identity-free reference lobbies, materialized snapshots/group counters and private control/query routes. Bound pagination, requests, duration, retained rows and the 1,000-game target; pause/resume without automatic startup replay or quota refunds.
- [x] Calculate grouped composition cores, champion/star presence, builds/items and matched recent/previous outcomes outside chat. Publish atomically, preserve prior results on failure and query SQL aggregates without reconstructing all raw games. Explicitly handle unknown versions/costs, stale samples, duplicate outcomes and selection bias.
- [x] Integrate read-only `get_meta_reference` into Coach `3.5.0` and compatible evidence/cache inputs into Diagnostics `2.2.0`. Preserve model/tool/context budgets, server scope, demo/public separation, previous history and validated references. Render only a small player-facing sample/patch notice when the reference is used.
- [x] Complete the actual seven-day Set 19 cohort: eight available seeds, 488 unique candidates, 487 accepted games / 3,896 boards, one ineligible candidate and one published snapshot. Keep the 1,000 target honest; all returned patches were unknown. Record 1,070 ms aggregation and 12.51–23.47 ms direct-loopback reference queries for this actual sample.
- [x] Verify all twelve original data tables against the backup with zero original-row changes/deletions, SQLite integrity and foreign keys. Pass 320 API tests (two optional PostgreSQL skips), 55 frontend tests, 56 offline cases, lint/format/types/build and local HTTP checks. Add ADR 0015, actual verification, operation commands and learning/interview examples.
- [ ] Review real generated strategic answers when the provider is available. Verified patch/cost coverage, broader cohorts, named-archetype classification, calibrated statistical uncertainty, browser visual/E2E, live PostgreSQL and hosted/public live operation remain separate work.

See `docs/verification/high-elo-reference.md` and `docs/learning/19-high-elo-reference.md`. No model/key/billing change, generation/embedding request, publication or remote push.

## Coach answer relevance follow-up — 2026-12-07

- [x] Review the three latest actual successful saved turns and tool results locally, without replaying personal text to a provider. Identify repetitive irrelevant caveats, unknown cost mistaken for insufficient sample, unsupported item-adaptation praise and an Ahri core incorrectly associated with another trait's statistics.
- [x] Version Coach `3.6.0` for direct answers, relevant caveats, outcome-versus-popularity sorting and specific support for praise. Keep backend evidence controls and audit limitations. Shorten the instructions after the existing context regression catches overflow; preserve budgets and full current evidence.
- [x] Add structured no-evidence reasons and optional one-to-ten personal-core comparison to the existing reference tool. Reuse unchanged v1 keys; match all saved groups within exact set/queue/raw patch, not just top results. Calculate partial-window/status/counts, preserve comparison evidence/output and include both inputs in lineage. Reject unscoped comparison and identity overrides.
- [x] Verify 330 API tests with two optional PostgreSQL skips, 56 offline cases, Ruff lint/format, strict mypy and running backend HTTP/schema checks. Update ADR 0015, architecture, case review and learning/interview notes. No migration, provider calls, new acquisition, quota/model changes, frontend changes, publication or push.
- [ ] Review new real-model answers for tone, selection of the new comparison argument and strategic correctness. Automated replay and deterministic matching do not establish semantic quality.

See `docs/verification/coach-meta-relevance.md`. Previously saved answers retain their original contents and prompt versions.

## Ahri build entity-resolution follow-up — 2026-12-07

- [x] Inspect the actual saved BiS turn and two queries locally. Reproduce `Ahri` returning empty while canonical `DA_19_Ahri` returns three eligible builds with 56/84/33 observations. Identify the misleading sample claim as generated text and the insufficient-evidence footer as fixed UI conditional text.
- [x] Resolve exact IDs or unique stored display names inside the selected snapshot; preserve arguments, canonical data, thresholds and actual resolution. Return unknown/ambiguous reasons with bounded candidates; reject fuzzy/arbitrary/cross-scope matching. Version prompt `3.6.1` for reporting observed builds without requiring a definitive mandatory tree.
- [x] Pass 340 API tests with two optional PostgreSQL skips, 56 offline cases, Ruff lint/format and strict mypy. Restart only the confirmed local API tree after stale reload behavior, verify the real saved build query over HTTP and retain both HTTP checks. Update architecture/ADR/case review/learning notes; no inference, collection, migration, frontend or quota change.
- [x] At the owner's follow-up, confirm the resolver is generic rather than Ahri-specific: all 94 distinct stored unit display names resolve in lowercase within the actual published snapshot. Verify plain `jinx`, `ahri`, `miss fortune`, `twisted fate` and `yasuo` over the running read-only API. Preserve the HTTP results in `.artifacts/reviews/champion-plain-name-checks-20261207.json`; no extra mapping table, provider call or implementation change was needed.
- [ ] Review the wording and item interpretation in a new real-model `3.6.1` answer; the deterministic lookup and native replay do not prove its strategic or conversational quality.

See the additional real case in `docs/verification/coach-meta-relevance.md`. No saved conversation rewrite, publication or remote push.

## Contextual statistical reference — 2026-12-07

- [x] Implement all six owner-requested improvements from saved final lobbies: contextual item/build groups, observed unit variations, trait tiers/counts, final-core contention, distributions/consistency and approximate mean-placement uncertainty clustered by lobby.
- [x] Version materialization as stats v2 while preserving the v1 core key and all original base counters. Reuse the existing tables, publish snapshots atomically, validate retained source hashes and add explicit private rebuild/CLI with operation exclusion, cancellation settlement, idempotency and execution/group/input bounds. No automatic collection/rebuild.
- [x] Expose exact composition filters, plain trait names, distinct group/window denominators, supported views/sorts, and explicit missing statistics/name/core reasons. Omit precise with/without deltas when counterpart support is too small; do not mistake association for causal item/unit effects.
- [x] Integrate Coach `3.7.0` and Diagnostics `2.3.0`; compact model-facing metadata and optional example rosters while retaining returned statistics, source records, full requested personal comparisons and current evidence. Verify composition → contextual-items → finish under unchanged call/context/quota bounds.
- [x] Back up the real database and explicitly rebuild 487 retained games / 3,896 boards into 147,511 group/window rows in 12,679 ms. Verify seven usable private HTTP reference queries, 9.26–46.88 ms for the six additional checks, and no changed/missing original rows across seventeen tables. All 42,624 original base counters also match v2 exactly. Preserve actual evidence locally.
- [x] Add owned calculation/denominator/context/uncertainty/rollback/cancellation/resource/privacy regressions and an actual hand-calculated clustered interval. Update ADR 0016, verification, runbook and learning/interview material. No migration, frontend change, new provider calls, dependency, key/model/quota change, publication or push.
- [x] Finish with 362 API passes (two optional PostgreSQL skips), 56 offline cases, Ruff lint/format and strict mypy. Confirm HTTP readiness, suppression of the real one-board counterpart delta and CLI idempotency (same snapshot/source timestamps, 338 ms). Keep all new math/orchestration validation separate from unperformed real-model quality review.
- [ ] Review new real-model replies for tool selection, depth and strategic correctness; ordinary automated replays do not establish model quality. Broader/current-patch coverage, named archetypes, round telemetry, optional live PostgreSQL and public operation remain separate.

See `docs/verification/contextual-reference-statistics.md` and `docs/learning/20-contextual-statistics.md` for final verification results and how to run the feature.

## Critical architecture and AI review — 2026-12-08

- [x] Review current module boundaries, runtime locks/lease, collector/materialization/storage limits, reference query plan, validation/eval coverage and current Riot contracts. Rerun 362 API tests (two PostgreSQL skips), 55 frontend tests, lint/format and backend/frontend typing without inference or new collection.
- [x] Reproduce an exposed delta with one with-unit observation versus 79 without under `min_samples=1`; reproduce different plain-name behavior in meta versus personal-pattern paths and unresolved punctuation spellings. Record actual results privately and leave application behavior unchanged during the requested analysis.
- [x] Require adequate support on both sides of unit comparisons, with explicit statuses and symmetric regressions (implemented in the following authorized milestone).
- [x] Unify scoped entity/name resolution across model-facing query paths and cover common punctuation/space aliases without arbitrary fuzzy matches (implemented below).
- [ ] Extend semantic quality evaluation and reviewed metadata/freshness coverage before stronger strategic claims or more volume.
- [ ] Refactor concentrated query/orchestration methods, verify actual reference queries on PostgreSQL and establish measured capacity targets. A separate durable worker, distributed coordination and larger acquisition/public access require independently scoped work.

See `docs/verification/architecture-review-20261208.md` for the historical review and the following milestone for implemented corrections. Regional/public readiness and live PostgreSQL remain unverified.

## Reliability and larger-reference preparation — 2026-12-08

- [x] Correct symmetric comparison eligibility and introduce a shared scoped name resolver for meta/personal patterns, including punctuation aliases and explicit unknown/ambiguous results. Add regressions for both comparison directions and common spellings.
- [x] Separate reference SQL construction/row mapping from persistence, extract Coach tool dispatch and pin reference snapshots per turn; verify publication between two reads cannot switch cohorts.
- [x] Add bounded streaming/disk-backed aggregation and persistent snapshot sources, preserving original group definitions and staged atomic publication. Match the legacy oracle, including absent-unit cross moments/windows.
- [x] Add explicit durable local worker jobs, separate process ownership, owner fences/heartbeats and shared provider pacing; preserve current collection caps and conservative reservations. Activate the local worker mode without new acquisition/inference.
- [x] Add configurable future-capacity ceilings, protected source retention, query indexes and an optional actual PostgreSQL reference/worker test. Local PostgreSQL execution remains skipped; private/public audience is unchanged.
- [x] Add six manual semantic challenge cases, metadata/freshness/catalog-hash contracts, build-record filtering and deterministic checks of declared numeric meta claims. New real-model semantic quality remains unmeasured.
- [x] Measure isolated 1,000/10,000-game synthetic workloads; verify an actual separate worker rebuild of the saved 487-game cohort in a backup copy, preserving 147,511 group/window results and all original values from 21 tables. Finish checks and document bounded capacity rather than regional readiness.

The owner authorized preparation for a future larger-access key, not expanded current acquisition, public inference, remote publication or paid services. Existing data and budgets must remain intact.

See [ADR 0017](docs/decisions/0017-durable-reference-processing.md), [verification](docs/verification/durable-reference-processing.md) and [lesson 21](docs/learning/21-processamento-duravel.md). API: **400 passed**, three live PostgreSQL skips; web: 55 passed; existing offline suites: 56 passed. Lint, formatting, types and web build passed. An in-use rebuild hit the old 60-second deadline safely; after applying a 120-second local deadline, the actual queued rebuild completed in 34.386 seconds. Provider quotas and original source data remain unchanged.

## Local process cleanup — 2026-12-08

- [x] Investigate the owner's Ctrl+C report with an actual process/port inventory. Confirm the API on 8000, Next.js on 3000 and a separately started background reference worker were still active; the latest collection was paused, with no active reference job.
- [x] Stop only verified project server trees, including their child processes, and preserve the Codex runtime, source files, database and quotas. Verify ports and remaining project servers after shutdown; keep servers stopped for the owner's next manual start.
- [x] Clarify foreground/background ownership and that stopping the collection CLI stops polling rather than independent services. Correct the runbook's stale readiness revision/topology. No collection, inference, migration or data deletion was requested for this cleanup.

## Reliable numeric answer delivery — 2026-12-08

- [x] Inspect the actual saved numeric failure and successful tool results. Distinguish it from the subsequent provider 503; do not invent a precise field/rounding cause absent from the old logs.
- [x] Introduce short current-turn fact prefixes, server rendering and server-owned canonical numeric claims in Coach 3.9.0. Preserve strict exact-value/source validation for old claims and remove the model-facing hash/value copy protocol.
- [x] Add a bounded verified-data fallback only for final numeric validation with usable latest-query groups. Discard rejected prose, retain failed execution metadata, mark the delivered answer's origin and preserve quotas, idempotency, security/source validation and personal-window requirements.
- [x] Add 15 credential-free cases and run 415 API tests (three live PostgreSQL skips), 55 web tests, lint/format/types/build and 56 existing offline cases. Retain the existing 24,000-character context budget and source coverage.
- [x] Replay the actual failed turn's saved query locally: three groups / nine exact numeric claims validated, zero provider calls, historical turn unchanged. Confirm the updated schemas on the already-running API; start no additional background service. Document the implementation and its semantic/provider limits.

See [verification](docs/verification/numeric-answer-delivery.md) and [the updated learning material](docs/learning/21-processamento-duravel.md). New sends use the correction; old failed turns remain historical records.

## Owner-authorized reference refresh — 2026-12-08

- [x] Back up the current database and replace the unstarted eight-seed queued request with an explicit broader collection within existing configured limits: Set 19, ranked BR, seven days, up to 50 eligible highest-LP seeds / 1,000 games / 2,000 HTTP attempts / three history pages. Do not raise quotas, change region, crawl opponents or generate AI answers.
- [x] Execute one leased worker in `--once` mode with official Riot access. The key was accepted; the three supported ladder queries yielded nine eligible selected seeds. Discover 557 distinct candidates, accept 556, reuse 487 saved lobbies, acquire 69 new lobbies and skip one candidate. Complete in approximately 162 seconds using 87 reserved requests, without exhausting the request budget.
- [x] Publish the 556-game / 4,448-board reference and verify an actual private Vayne build query reads it. Latest source game: 2026-12-08 14:29:05 UTC. The patch remains explicitly unidentified. Do not imply the result represents every game on the server or that all opponents have known high-elo rank.
- [x] Confirm all original raw reference lobbies remain unchanged, no foreign-key errors, and unchanged player/personal-match/generation/embedding counts. Preserve the verified backup and actual execution record privately. The one-shot worker and monitor exited after completion; no additional background server remains from this operation.

Actual results: `.artifacts/validation/reference-refresh-20261208-verified.json`. The target of 1,000 is a ceiling, not a promise; 556 eligible games were found in the requested cohort/window with the existing pagination bounds. No model/embedding calls, code changes or public/external submission were performed.

## Complete application assessment — 2026-12-08

- [x] Reassess source organization, API/private boundaries, persistence/worker operation, frontend components and the current statistical reference after the latest changes. Preserve application behavior and existing data during the assessment.
- [x] Rerun 415 API tests (three actual PostgreSQL skips), 55 frontend tests, lint/format/types/build and all 56 existing offline cases. Validate sources, histograms/descriptive counters and independent raw-board reconstruction of 345 champion groups, 13,327 builds and 290 supported clustered intervals; find no discrepancies in these checked calculations.
- [x] Measure actual limitations: 3,788/4,447 nonempty boards use identifier-based anchor tiebreaking; 0/94 current units have compatible reviewed cost; a missing Set 19 vector routes general/fundamentals searches to lexical; unsupported pooled-core star filtering produces an empty result; raw-ID discovery can skip later eligible pages in an owned reproduction. Record identity/Markdown and delivery-readiness gaps separately from formula correctness.
- [x] Inspect declared visual/accessibility tokens, component behavior/tests and complete current game-ID catalog coverage. Read/use the Browser skill and troubleshooting discovery; no browser was connected, so rendered visual/mobile/keyboard sign-off remains pending and is not claimed.
- [x] Record prioritized findings, exact evidence, strengths and verification limits in [the full review](docs/verification/full-application-review-20261208.md). No provider requests, corpus reindex, migrations, quota changes, code fixes, new background servers or publication were performed in this review.
- [ ] Address shared identity/domain metadata and reject unsupported statistics filters before stronger model-facing claims.
- [ ] Introduce and evaluate reviewed composition classification rather than treating the approximate equipped-unit core as a full archetype.
- [ ] Restore compatible embedding coverage and verify the common Set 19 semantic retrieval path with an explicitly authorized indexing operation.
- [ ] Improve bounded collection continuation using eligible games and clarify target/completion reasons; add the reproduced mixed-history regression.
- [ ] Complete safe answer formatting, rendered browser QA, reviewed local versioning and actual PostgreSQL verification.

## Phase 6 — Later

### Operational follow-up — 2026-12-04

- [x] Investigate Gemini connection failures using read-only execution records: two failed calls returned `ai_provider_unavailable` before receiving a model response. AI/key/model configuration is present. Do not attribute this transport error to the Riot key or infer a quota failure.
- [x] Confirm HTTPS reachability and validate the configured Gemini key/model with official SDK model metadata, outside the tool environment's network restriction. The metadata check sent no generation/embedding/player text.
- [x] Initial restart did not resolve the owner's retry. Process inventory found an API tree left from November 27 and an orphan reload worker still serving port 8000. Stop confirmed project trees/workers (native taskkill was needed where Stop-Process failed), start one unrestricted local API and verify its listener/health. Preserve database contents and quota reservations.
- [x] Add bounded backend-only transport exception type/OS/TLS-code logging and provider HTTP status logging. Never log raw exception messages, credentials, URLs or prompt contents; mocked SDK tests verify privacy and one-attempt behavior.
- [x] Verify a real, noncached diagnosis through the running API using only the already authorized fictional demo: HTTP 200, validated/saved report, actual model `gemini-3.5-flash-lite`, 3,957 ms, supplied usage 2,026 input / 1,205 output / 3,231 total tokens. Failed attempts remain counted. No personal match history or new embeddings sent.
- [x] Owner confirmed the chat worked after final process cleanup and a page reload. Final credential-free regression: 152 passed, 2 PostgreSQL skips; Ruff lint/format and strict mypy passed. Read-only checks confirmed API health and the saved successful demo report. The exact exception behind the original discarded transport failures was not recorded; no specific DNS/TLS/firewall cause is claimed.

- [ ] Evaluate screenshot analysis, LangGraph, advanced observability, MCP, composition lab, stronger auth and approved public Riot access independently.
