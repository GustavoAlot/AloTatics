# ADR 0009 — Versioned official game assets as presentation metadata

- Date: 2026-12-04
- Status: Accepted; locally verified, browser visual QA unavailable

## Context and sources

History, match detail and overview previously displayed canonical game identifiers as formatted text. The owner requested champion portraits and trait/item icons. Match observations identify game objects; official static metadata supplies localized labels and image paths. These are distinct sources and must not be merged into stored match evidence or AI context.

The [official TFT Data Dragon documentation](https://developer.riotgames.com/docs/tft#data-dragon) was checked on 2026-12-04. Legacy exports use standalone splash images; the new pipeline adds square champion `image.icon` files and changes identifiers. Missing/empty image references are possible. The installed Next.js image documentation was consulted for remote image restrictions, error handling, sizing and optimization.

## Decision

1. Add a frontend-only `features/game-assets` owner. No API endpoint, table or migration is needed for this presentation feature. Canonical IDs, metrics, report evidence and model inputs stay untouched.
2. Capture seven reviewed official `pt_BR` catalog snapshots for sets 13, 15, 16, 18 and 19. Store only identifiers, localized labels, safe standalone filenames and provenance (source URLs, canonical-source SHA-256 and capture time), without champion costs, descriptions or unrelated game statistics.
3. Use `scripts/build_game_asset_catalogs.py` for explicit refresh; its default action validates committed snapshots offline. It fetches only fixed official public URLs, without settings/dotenv, player data or provider keys. Prepare all catalogs before replacing files. Do not contact a CDN during CI or automatically map every new patch/set to latest.
4. Prefer an exact reviewed patch within the requested set. If unavailable, use the last reviewed snapshot of that same set, resolving exact IDs only. Unknown sets/IDs retain readable text. A unique case-insensitive ID match is allowed; ambiguous matches are not. This is artwork fallback, not reconstruction of unavailable patch statistics.
5. One authored demo trait ID (`TFT13_Conqueror`) maps to the verified official `TFT13_Warband`/Conquistador entry only for labeled demo observations. Never apply that alias to real observations or rewrite stored fixtures.
6. Load only the selected catalog chunk and memoize its promise per page. Validate it with Zod and scope-check its set/version. Use `image.icon` where provided, otherwise the catalog's full standalone image; never invent a filename or substitute another set's champion.
7. Serve images through Next.js optimization with explicit dimensions, lazy loading, caching, an exact Riot CDN hostname and bounded champion/trait/item path patterns. Disable redirects and cap upstream image bodies at 5 MB. No visitor/profile identifier or AI key participates in these fetches. Update the player privacy page accordingly.
8. History shows all observed final units with portraits, actual match stars and accessible names/tooltips. Match detail and overview use localized icons/labels for champions, traits and named items. Existing raw numeric item IDs without a verified catalog mapping remain unidentified; no guessed item is shown.
9. Failed images/imports fall back to readable names/initials without retry loops. Scope changes cannot retain another set's image. Compact portraits support keyboard focus and Escape dismissal of their tooltip. Layout uses reserved image dimensions and existing responsive grids/table scrolling.

## Evidence and limits

Offline parser tests cover old/new image fields, variant IDs, wrong-set exclusion, unsafe paths, ambiguity, nameless placeholders and absent images. Frontend tests cover resolution, demo-only aliases, safe fallbacks, scope changes and actual three-view integration. Twenty-one official image checks and two local optimized-image GETs passed; see [verification](../verification/game-assets.md).

This is a reviewed static catalog, not a current-meta service or universal historical coverage. New releases require updating the reviewed targets and static frontend loaders, regenerating catalogs and reviewing the diff. An unavailable Set 15 Galio entry stays readable without a guessed image. CDN availability is external; visual/mobile/browser QA and public release gates remain separate. No Riot match request, Gemini call, credential, paid dependency, publication or push was needed.
