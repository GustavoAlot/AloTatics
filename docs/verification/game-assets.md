# Official TFT portraits and icons — 2026-12-04

Scope: champion portraits, trait icons and available named-item icons in history, match detail and overview. Canonical snapshots, deterministic metrics, model inputs and HTTP contracts remain unchanged. No database migration or real Riot/Gemini request was made for implementation/validation.

## Implemented and actual sources

`features/game-assets` owns the typed catalog loader/resolver, reusable image/fallback component and styles. Seven committed metadata snapshots come from the official public Data Dragon, in `pt_BR`:

| Set | Data Dragon releases |
| --- | --- |
| 13 | `14.23.1`, `14.24.1` |
| 15 | `15.16.1`, `15.17.1` |
| 16 | `15.24.1` |
| 18 | `16.22.1` |
| 19 | `16.23.1` |

Source paths were checked against actual public JSON, not inferred from a champion name. Each catalog retains its source URLs, canonical-document hash and measured snapshot capture time. The older live-set exports and the new square-icon format were both inspected. No player IDs/questions were sent while fetching these public assets.

The compiler filters explicit set ownership, preserves generic items, rejects unsafe filenames and skips nameless internal placeholders. The resolver selects the reviewed exact patch or a fallback within the same set; it never switches sets. The sole authored demo alias is source-gated. A unique case variation handles the observed lowercase Lee Sin ID without modifying stored data.

## Actual validation

- API/core suite: **182 passed, 2 PostgreSQL/pgvector skips**. Eight new offline catalog-parser cases supplement the existing 174 tests. Ruff lint/format passed; strict mypy still covers 80 app source files.
- Frontend: **26 passed in five files**. Eight new cases cover catalog compatibility, modern icons/case, the demo-only alias, accessible names/stars, image failure, scope changes, all final-board units, match detail and overview. Existing behavior/architecture tests remain passing.
- ESLint, TypeScript, Prettier and optimized Next build passed. No new package/dependency was installed.
- Offline catalog validation: seven valid catalogs, five reviewed sets. Network access/keys are not needed for this check or the tests.
- Live CDN smoke: **21/21** image samples returned HTTP 200 with image content types, one champion/trait/item from each release. This is a sample, not a claim that every remote image URL was checked.
- Local Next image delivery: Set 13 Akali and Set 19 Ahri returned **HTTP 200, `image/webp`**, through the configured optimizer. The resulting public portraits were inspected as local images. Source splash versus modern square-image handling both worked.
- Private HTTP app smoke passed pages/assets, retired-route 404s, fixture history/detail, metrics, saved diagnostics/conversations and knowledge status without model/embedding requests.

Source/HTTP evidence is ignored in `.artifacts/ddragon`, `assets-cdn-smoke.json`, `assets-image-proxy-smoke.json`, `asset-13-portrait.webp` and `asset-19-portrait.webp`. The game-ID-only inventory/coverage audit contains no profile IDs, match IDs, questions or private player identity. The sole unavailable observed champion mapping after normalization is `TFT15_Galio`, which remains text rather than borrowing a different set's image.

The supported Browser skill was read and selection retried for local visual QA. It returned `No browser is available`; the documented troubleshooting check found an empty browser list. No standalone browser fallback was installed. DOM tests and HTTP/image checks do not establish real-engine layout, mobile, pointer or responsive QA.

## Refresh and operation

```powershell
# Offline validation; safe for CI.
.\.venv\Scripts\python.exe scripts/build_game_asset_catalogs.py
# Explicit refresh from fixed official public sources; no key or dotenv.
.\.venv\Scripts\python.exe scripts/build_game_asset_catalogs.py --refresh
```

After adding a reviewed release, update `TARGETS` and the static loaders in `features/game-assets/catalog.ts`, regenerate, inspect provenance/asset diffs and run checks. The current implementation is not an automatically updated all-set catalog. Unknown/missing scopes, numeric-only items and failed CDN images keep readable fallbacks. Names are localized only in presentation; source IDs, metrics and stored analysis remain canonical.

Normal startup is unchanged. The existing API remains private on 8000; the web app is on 3000. The public mode remains fixture-only and live private endpoints remain blocked. No public deployment, external submission, billing or remote push occurred.
