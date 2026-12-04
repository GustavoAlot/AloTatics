# Player-facing UI refresh

Requested after Phase 5 on 2026-11-27; no new roadmap phase or public release.

## Changes

- One shared header combobox searches full `Nome#Tag` IDs and lists demo/saved profiles without duplicates. Saved selection reads existing history; refresh explicitly synchronizes. Arrow keys/Enter/Escape support is implemented, with a named input/listbox and visible focus styles. Interaction verification remains pending below.
- Only overview, history, Coach and Insights appear in navigation. Landing/footer/privacy copy addresses players. Lab/settings pages are retired (404); local backend observability/configuration/knowledge operations remain available through API/docs.
- Insights renders findings/recommendations without evidence, execution JSON, token/model metadata or the training-plan section. Coach renders conversation answers/suggested actions without tool traces or evidence panels. These original records and controls remain in the backend/database.
- Read-only `/knowledge#document-{id}` links preserve existing authored source URLs. No corpus, vector, hash, prompt, API contract, migration or generation behavior was changed.
- `presentation.ts` removes technical prefixes and separates camel-case words for display. Both `DA_18_Vanguard` and `TFT18_DA_18_Vanguard` become `Vanguard`. This is not an official translation/asset catalog; canonical stored identifiers remain intact.
- Shared profile/filter controls are disabled while a report/message is being generated. Existing scoped reports, preserved failures, persistent conversation history and idempotent send retries remain.
- Demo labels, explicit generation, concise privacy links and stale-report notices remain visible.

## Verification

- Credential-free API regression suite: **151 passed, 2 skipped** (no PostgreSQL server configured).
- Final frontend ESLint, Prettier, TypeScript and production build passed; Ruff lint/format and strict mypy also passed (51 application source files).
- Direct Node assertions passed for compound/simple prefixes, unchanged numeric prose, internal-reference cleanup, Riot ID whitespace/invalid input, profile deduplication and saved-search filtering. No dependencies added.
- Updated `scripts/smoke.py` passed against actual local HTTP: pages/assets, one combobox per workspace page, retired route 404s, demo sync, deterministic dashboard/detail, saved report/conversation reads and source catalog. It does not execute client JavaScript.
- Read-only Zod validation accepted actual saved demo/real responses: four deduplicated profile options, 44 formatted game labels and one saved report with its original evidence/execution intact. No provider calls were made by this check.
- Supported browser setup returned `No browser is available`; discovery returned an empty list. No visual/keyboard/responsive QA or screenshots are claimed. Verify dropdown selection, cross-page profile persistence, mobile overflow and generation states interactively when a browser is available.
- No new real Riot, Gemini generation or embedding requests were made. No database deletion, quota change, push, submission or deployment.

The Phase 5 `.artifacts/public-demo-candidate.zip` is an earlier source snapshot and does **not** include this refresh. Build a new named candidate only when preparing a separately approved publication.
