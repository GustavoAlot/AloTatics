# Player UI readability and unavailable versions — 2026-12-04

Scope: improve typography, visual hierarchy and information density, and stop showing an unavailable client-version placeholder as a patch. This is a presentation refinement: the database, normalized observations, metric calculations, API schemas, source IDs and AI orchestration are unchanged.

## Cause and handling

A read-only inspection found 90 of 130 saved snapshots with a nonnumeric patch, affecting sets 18/19. In every affected snapshot, `patch` equals the stored `game_version`. The existing normalizer preserves the raw client string when it cannot extract a numeric patch; those records contain `TFT Unreal Version ?.?.?.?`. There is no reliable patch number in that field. No patch was reconstructed from a date, asset release or assumed current version.

`shared/presentation.ts` now recognizes numeric patch labels and returns no label for unavailable values. History and match detail omit the meaningless patch suffix; generated prose uses a readable unavailable-version phrase. The patch filter and performance-by-patch panel appear when useful numeric versions exist. If a user already selected an opaque unknown value, that exact selection remains available under a readable label; filtering is not silently changed. Canonical strings remain in stored data, queries, grouping keys, asset scope and audit evidence.

## Visual changes

- Shared type scale in CSS: 13 px captions, 14 px small text, 15 px labels/data and 16 px body text; 18 px section headings and 30–40 px page headings at the default browser size. These are source token values, not browser-computed measurements.
- Native system font stack, tabular numeric figures, stronger secondary-text contrast, graphite surfaces and restrained purple accents. No font download or dependency.
- Larger card headings, more spacing, rounded panels, clear filter grouping and right-aligned statistical columns. Existing responsive grids, table scrolling, focus and reduced-motion behavior remain.
- Direct Portuguese page titles replace repeated English brand captions. Redundant saved-record counts, zero-exclusion footers, repeated source/date notices, arbitrary conversation-capacity fractions and empty patch comparisons are removed from player views.
- Demo labels, filter scope, sample sizes, comparison caveats, privacy disclosures, disabled/busy states, source pictures and server quotas remain. Match detail has a compact context strip instead of repeating its date/provider notice.

## Actual validation

- **37 frontend tests passed in five files**: existing 26 plus six patch-format cases, unavailable-version prose and four scope/view regressions. Checks cover overview/history/detail absence of the placeholder, hidden useless patch controls, canonical known filter values and retention of an already selected unknown value. Actual match data passed to the components is unchanged.
- ESLint, TypeScript, Prettier and optimized production Next build passed.
- Ruff lint/format passed for the changed HTTP smoke script and existing Python files. No Python application code or migration changed; this milestone does not claim another backend suite run beyond the separately recorded game-assets results.
- Updated local HTTP smoke passed landing/overview/history/Insights/Coach/knowledge/privacy, generated assets, detail route, retired-route 404s, health/CORS/request ID, demo data, saved diagnosis/conversations and knowledge status. It performs the documented fictional sync and never calls Riot match endpoints, Gemini or embeddings.
- Read-only aggregate evidence: ignored `.artifacts/readability-patch-audit.json`, without player/match IDs or conversation text.

The supported browser selection again returned `No browser is available`; documented troubleshooting found no connected browsers. Visual/mobile/pointer checks remain unverified. Component and HTTP checks do not replace a real browser review or establish accessibility certification.

Normal startup is unchanged, and the local app remains on 3000/8000. No provider call, credential change, migration, publication, remote push, paid dependency or external submission was performed. Known source versions still display normally; unavailable values remain explicitly unavailable in the underlying data.
