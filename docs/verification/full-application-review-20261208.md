# Full application review — 2026-12-08

## Assessment and scope

The application has a credible engineering foundation for a private AI portfolio: a modular monolith with explicit process boundaries, deterministic statistics, database migrations, durable collection jobs, source lineage, bounded generation/retrieval and meaningful credential-free tests. It is not yet a validated public analytics product or a dependable automatic selector of the best complete TFT archetypes.

The strongest part is the correctness and traceability of the descriptive calculations checked here. The largest remaining risk is semantic: which boards a composition group actually represents, what names/roles/costs a model receives, and how strongly it interprets a selected observational result.

This was an assessment, not an implementation of the recommendations. Application behavior, provider keys, quotas, corpus/index contents and original data were preserved. Existing HTTP reads and owned offline reproductions made no Riot, generation or embedding requests. External browsing used primary Riot, W3C and statsmodels documentation only.

**Visual scope:** the Browser skill was read and used for connection discovery. Setup returned no available browser, and the documented troubleshooting inventory returned an empty list. No screenshot, rendered desktop/mobile layout, keyboard traversal or visual browser test was performed. UI findings below come from source, saved response content, accessibility/component tests and static token checks. A rendered visual sign-off remains pending; an attractive source design is not evidence that every screen works at every viewport.

## Findings in priority order

### F1 — High priority: composition anchoring is mostly decided by identifier ties

Location: [`meta/aggregate.py`](../../apps/api/app/modules/meta/aggregate.py), `composition_definition`, lines 23–45.

The current rule selects the unit with the most recorded items, then the most stars, then the lexicographically first canonical ID. It joins this unit with the dominant active trait. This is documented as an approximate core, but it is too weak for strong claims about carries, complete compositions or optimal transitions.

Measured on the latest published cohort: **3,788 of 4,447 nonempty boards (85.2%)** had multiple units tied on the first two criteria, so the identifier broke the tie. That choice is deterministic and reproducible, but it has no demonstrated strategic meaning. The largest `Ahri / KDA` core has 355 board observations and 178 distinct unit rosters when stars are ignored. Roster variation alone is not an error—legitimate comps have flex slots—but it demonstrates why a pooled core should not be presented as one fixed lineup.

Impact: perfectly calculated rates can describe a mixture that does not answer a player's intended composition/carry question. More games reduce some sampling noise without correcting this definition.

Recommendation: keep the existing definition versioned and label it as an observed approximate core. Add reviewed, set-scoped archetype rules only when exercised: required/optional units, relevant trait tiers, carry/frontline roles, variants and an explicit unclassified/ambiguous result. Evaluate classification against labeled boards before promising MetaTFT-like composition recommendations. Do not replace the rule with an LLM guessing the archetype or silently alter historical group keys.

### F2 — High priority: frontend identity metadata and model-facing domain metadata are disconnected

Locations: [`game-assets/catalog.ts`](../../apps/web/src/features/game-assets/catalog.ts), [`players/catalog.py`](../../apps/api/app/modules/players/catalog.py), [`meta/service.py`](../../apps/api/app/modules/meta/service.py), `tool_report`.

The reviewed frontend catalog can resolve all **94 observed champion IDs, 145 item IDs and 49 trait IDs** in this cohort, including case-insensitive unique matches. Its entry distinguishes `DA_KrakensFury` (Fúria do Cráquem) from `DA_GiantSlayer` (Mata-Gigantes). A saved Coach `3.8.0` answer nevertheless described the former as the latter while copying the associated numbers correctly. Numerical reference validation does not validate that item translation.

Separately, **0 of 94 observed units** have a reviewed cost in the current published reference. The exact-patch cost policy is intentionally conservative: this reference's patch is unknown. HTTP filtering for cost 4 correctly returns `cost_data_unavailable`, rather than inventing costs from rarity. That is a safe response, but the requested product capability remains unavailable.

Recommendation: establish shared, reviewed identity facts for backend and frontend and send names alongside IDs to the model. Keep identity/art labels separate from balance metadata. Add unit costs, roles and item classifications only with compatible verified provenance/version scope; a fallback image release does not establish the gameplay patch. Extend semantic evals to check named items and roles, not only values or known evidence IDs.

### F3 — Medium priority: incomplete embedding coverage downgrades common Set 19 searches

Location: [`knowledge/service.py`](../../apps/api/app/modules/knowledge/service.py), `search`, lines 209–225.

There are 21 current documents/chunks and 20 active compatible vectors. The missing vector belongs to `official-set19-quests`, a fundamentals document. With Set 19, unknown patch and no category, 20 chunks are eligible but only 19 have active vectors. The current completeness guard therefore routes the **entire eligible search** to lexical matching. Fundamentals queries have the same issue (6 of 7 eligible vectors); strategy and methodology have complete compatible coverage.

A real local search with a provider stub that forbids remote embeddings returned `method=lexical`, `fallback_reason=not_indexed`. This verifies the runtime branch without spending the owner's quota. The embedding integration is enabled; the observed fallback is not just a disabled-feature assumption.

This is intentional safe degradation, not lost data or fabricated semantic coverage. It still weakens the ordinary semantic retrieval path users may believe they are using.

Recommendation: explicitly index the reviewed missing chunk when authorized, verify exact corpus/model/hash readiness and add a regression for the common Set 19 scope. A later hybrid policy could combine compatible semantic results with lexical results for unembedded notes, with honest per-hit metadata; it should not pretend missing vectors exist. Indexing during this read-only review was not performed.

### F4 — Medium priority: accepted composition-star filters can manufacture an empty result

Locations: [`meta/schemas.py`](../../apps/api/app/modules/meta/schemas.py), `MetaQuery.comparison_view`, and [`meta/query_builder.py`](../../apps/api/app/modules/meta/query_builder.py), lines 32–35.

The schema accepts `view=compositions, stars=2`, but composition definitions are materialized with `stars=0` as the pooled-core marker. The SQL applies an equality filter on those stored stars. Verified against the running private API:

| Query at Set 19 | Actual result |
| --- | --- |
| `{"view":"compositions","character_id":"Ahri","min_samples":1}` | HTTP 200, `ok`, five groups |
| Same query plus `"stars":2` | HTTP 200, `no_evidence`, `no_groups_meet_filters` |

Impact: a request accepted as meaningful can tell the model that the sample is absent, when that particular filter was never implemented for pooled cores. That can reproduce the frustrating distinction between “we have no observations” and “this view cannot answer that filter.”

Recommendation: reject unsupported view/filter combinations explicitly or implement and version their real semantics. Explain the unsupported filter through the tool contract; do not silently drop it or remove the other correct validation controls.

### F5 — Medium priority: collection discovery can stop before eligible matches are explored

Location: [`meta/service.py`](../../apps/api/app/modules/meta/service.py), discovery around lines 253–285.

Discovery currently stops when raw unique match IDs reach the target, before inspecting queue/set/completeness eligibility. Candidate truncation then uses `target * 3`. An owned offline provider reproduced this case:

- Target 10; three permitted history pages; request budget 400.
- First page: 100 candidates from an incompatible/incomplete source, which normalize to no eligible lobby.
- Second page: 10 eligible games exist.
- Actual requested page starts: `[0]`. The run finishes `complete` with zero accepted games, zero snapshots and only 32 reserved calls.

This is not evidence that the latest real 556-game refresh lost games: that run explored its discovered frontier and is a separate measured result. It is a confirmed limit on calling the current collector an exhaustive “maximum eligible matches” collector for mixed histories.

Recommendation: base discovery continuation on accepted eligible games, remaining bounded frontier/pages and remaining budgets. Preserve explicit seeds, deduplication, request reservations and no opponent expansion. Distinguish completion of an attempted run from target reached or eligible source exhausted.

### F6 — Lower priority: response formatting is still plain text

Locations: [`coach-view.tsx`](../../apps/web/src/features/coach/coach-view.tsx), line 41; [`shared/presentation.ts`](../../apps/web/src/shared/presentation.ts), `displayAnalysisText`.

The Coach renders a string in a paragraph with preserved whitespace. Presentation formatting removes internal game/evidence prefixes but does not parse Markdown. Five saved successful historical answers contain `**` markers, which will remain literal text through this path. This is a source-level finding; no screenshot of their appearance was captured.

Recommendation: define a small supported response-format contract or render a safe Markdown subset into semantic React elements. Keep raw HTML disabled and test links, lists, long text, focus and mobile layout. Continue keeping execution traces, configuration and evidence catalogs out of player screens.

### F7 — Delivery readiness: the working application is not a reproducible committed release yet

The inspected working tree had 71 modified entries and 90 untracked entries. `git ls-files apps/api/app/modules/meta` returned zero tracked files. `.env` and `.artifacts` were correctly ignored.

Impact: a working local feature is not necessarily present in the version another engineer can clone or the CI can check from the current commit. This is especially relevant for an AI engineering portfolio.

Recommendation: after resolving the prioritized correctness/product issues, review source/fixtures/licenses and commit a complete coherent local milestone with locks, migrations, tests and documentation. Remote push/publication requires separate owner authorization. No commit or publication was performed here.

## Statistics: what was actually verified

Latest published reference: **556 games, 4,448 terminal boards, nine selected high-elo BR seed profiles**, standard ranked queue 1100, Set 19, unknown patch. Opponent ranks at match time are not known and repeated-player dependence is not removed by anonymization. The data includes one terminal board without units; that is a coverage fact, not proof of a malformed game.

| Check | Actual result |
| --- | --- |
| Retained sources and complete placements 1–8 per lobby | 556 sources; all eight placements present |
| Stored source payload hashes versus recorded hashes | Zero mismatches |
| SQLite foreign-key check / schema | Zero violations / `0009` |
| Group/window rows checked for histogram/count/sum/win/Top 4 consistency | 162,450; no discrepancies |
| Histogram median, population standard deviation and bottom-two rate | No discrepancies in the checked rows |
| Independent raw-board reconstruction of all-window champion groups | 345 groups; matched |
| Independent raw-board reconstruction of all-window equipped-build groups | 13,327 groups; matched |
| Independent per-lobby residual reconstruction of supported base-view mean intervals | 290 intervals; matched |

The interval recomputation used per-game residual sums directly rather than reusing the production moment formula. The intercept-only finite-cluster correction is consistent with the general [statsmodels cluster covariance implementation](https://www.statsmodels.org/stable/_modules/statsmodels/stats/sandwich_covariance.html). This is evidence for the stated formula and checked dataset, not broad empirical calibration or a proof of every contextual membership rule.

The whole cohort has exactly 556 observations at each placement, so its unconditional mean/Top 4/win rate are mechanically 4.5 / 50% / 12.5%. Useful meta results come from conditional groups and clearly stated denominators, not reporting those unconditional values as player insights.

Important statistical limits remain:

- The cohort comes from nine selected seeds' lobbies, not a representative sample of the entire server. More observations from the same selection mechanism do not remove selection bias.
- Board observations within a lobby are dependent. The clustered mean interval addresses its stated within-game correlation approximation, not all repeated-player/time dependence, confounding or multiple ranking comparisons.
- Of 2,521 all-window groups meeting a 20-observation floor, 800 have fewer than 30 contributing lobbies. Those groups can be descriptively useful but lack the supported mean interval. Minimum sample thresholds are heuristics, not evidence that a selected “best” group is definitively optimal.
- Surviving longer changes obtainable stars/items. Final-board build associations do not isolate what an item caused. Three recorded item names/IDs are not confirmed classification of three completed items.
- Recent/previous halves are game-order windows within the stored version scope, not a controlled before/after patch experiment. The current raw patch is unidentified; neither publication time nor an art-catalog release confirms it.
- Full lobby/source reconstruction depends on the bounded retention policy. Hashes support change detection; they are not digital signatures proving provider authenticity or indefinite retention.

## API, persistence, architecture and operation

Strengths exercised in code/tests: feature-owned models/services/ports, acyclic dependency boundaries, typed Next.js/FastAPI transport, Pydantic input/output contracts, SQLAlchemy/Alembic, explicit factories, conservative request accounting, shared Riot pacing, timeouts/backoff/cooldowns, idempotent UUID sends, source manifests/hashes, hidden staged publication, durable worker claims/fences, protected source retention, safe event metadata and verified SQLite backup/restore procedures.

Private reference HTTP measurements used three sequential requests per query on the existing local API. Median whole-request times were about 15.37 ms for compositions, 15.36 ms for Vayne builds, 35.65 ms for unit variations, 16.37 ms for traits, 6.76 ms for contention and 5.52 ms for the explicit unavailable-cost result. The slowest observed request was 71.49 ms. This is a small local read sample, not a load/concurrency or regional-throughput test.

The topology remains one API owner plus one optional reference worker and one web process. Reference work has a separate persistent queue, but generation coordination is not multi-API ready. The 10,000-game synthetic benchmark from the earlier milestone repeats a small catalog and does not establish capacity for 10,000 diverse real lobbies or a whole region. SQLite is appropriate for the current local use; actual hosted PostgreSQL/pgvector/reference-worker execution remains unverified locally.

There are still concentrated methods: `coach/service.py` has 731 lines and its loop spans 222 lines; `meta/queries.py:report` spans 192; the diagnostic generation method spans 197. This is a maintainability opportunity, not a reason to replace the feature organization or add microservices/frameworks. Extract coherent tested steps when changing those behaviors, rather than optimizing for file length.

The current private audience is enforced deliberately. Public production rejects live/private activity and uses a credential-free read-only fixture candidate. Those are appropriate boundaries, not existing anonymous public inference. Public use would require audience/authorization/abuse controls, operational evidence and current Riot registration/approval decisions. [Official TFT policy](https://developer.riotgames.com/docs/tft) still applies before publication; no legal or provider approval is claimed.

## UI and accessibility: source assessment

Positive implemented details: consistent graphite/purple palette, restrained semantic colors, 16 px body text, named text-size tokens, 47 px primary button height, focus-visible treatment, skip link, responsive CSS breakpoints, reduced-motion support, accessible profile combobox controls, labeled match table, per-portrait names/stars/fallbacks, loading/empty/error states and a polite Coach transcript log. Main navigation stays player-facing.

Static declared-token contrast ratios were 16.75:1 for body text/background, 8.50:1 for muted text/panel, 7.07:1 for accent/panel and 7.03:1 for primary button text/fill. These selected pairs exceed the normal-text threshold described by [W3C WCAG contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html). They are not measurements of every rendered element and are not a WCAG conformance claim.

Catalog identity coverage was complete for observed game IDs, but this does not prove every external image URL loaded, tooltip fit or mobile layout was verified. Remaining visual checks: 360/390 px mobile, tablet and desktop layouts; overflow at 200% zoom; actual table/chart readability; keyboard-only profile/chat use; screen-reader announcement behavior; long responses and failures; asset loading/error fallback; image-name access on touch devices. These require a connected browser and were not fabricated from source tests.

## Validation and next work

Completed locally during this review:

- 415 backend tests passed; three actual PostgreSQL tests skipped because `TEST_DATABASE_URL` was not configured.
- Ruff lint/format and strict mypy passed.
- Web ESLint, TypeScript, 55 tests and production build passed.
- Existing offline suites passed: 19 Coach/window + 25 retrieval/resilience + 12 guardrails = 56. These do not establish real-model semantic quality for Coach 3.9.0.
- Actual database/source checks, independent recounts, HTTP filter reproduction, guarded local RAG reproduction and the owned mixed-history collector reproduction described above.

Prioritized next increment: **shared reviewed identity metadata and coherent query contracts, then evaluated composition classification; restore intended embedding coverage; make collection continuation eligibility-aware.** Follow with safe response formatting, browser QA, a coherent committed milestone and actual PostgreSQL checks. Additional infrastructure is not the highest-value next step.

Private review evidence is retained under `.artifacts/reviews/`: `full-review-measurements-20261208.json`, `core-definition-review-20261208.json`, `reference-query-http-20261208.json`, `rag-coverage-review-20261208.json`, `collection-candidate-repro-20261208.json` and `evals-full-review-20261208.json`. The owned audit/reproduction scripts are beside them. They contain no credentials and were not published.
