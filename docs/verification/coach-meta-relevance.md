# Coach meta relevance follow-up — 2026-12-07

## Observed problem

The owner asked for a review of the latest saved conversation. Three actual successful Coach `3.5.0` turns were inspected locally with their recorded queries. Personal text was not replayed to Google. This is a qualitative case review, not a quality score or an A/B benchmark.

- A cost-four carry question received an empty cost query, followed by unrelated composition statistics. The answer described insufficient data, although the real blocker was missing compatible cost metadata.
- A follow-up about a composition repeated regional/global coverage and missing round decisions, despite those warnings not changing the requested outcome comparison. The UI already displays sample size, patch and freshness.
- A question comparing five personal boards praised item adaptation without supporting decision history. It associated a personal Ahri core with the first Ahri group returned by a frequency query. Sharing a champion does not establish group identity.

Read-only reconciliation against the already published snapshot confirmed that the personal Ahri core belongs to **Ahri · Choreographer**, not **Ahri · KDA**. The respective groups have 136 versus 315 observations, average placement 3.956 versus 3.876, and Top 4 rates 60.29% versus 61.27%. These are separate approximate cores, not named-archetype classifications. No new acquisition or inference was needed to identify the mismatch.

## Implemented changes

- Coach prompt `3.6.0` leads with the requested conclusion, avoids repetitive boilerplate and separates audit `limitations` from useful player prose. It asks for outcome ordering when evaluating performance, frequency ordering for popularity, and specific support before praising decision quality. Missing decisive evidence must still be explained.
- `MetaReport.reason` separates `cost_data_unavailable`, `no_compatible_snapshot` and `no_groups_meet_filters`. An unknown cost is not represented as a small sample.
- `get_meta_reference` accepts optional `compare_recent_count` from one to ten for unfiltered full-window composition queries. The backend applies the existing v1 core rule to the server-owned dashboard and looks up exact keys in the selected published snapshot, including groups outside the returned top list. It never scans all source lobbies or starts collection.
- Comparison rows distinguish matched, below-minimum, unobserved, incompatible set/queue/raw patch and missing board. Counts and partial-window status are calculated in Python. A match means enough observations for that core, not proof it is good. A missing or small group does not prove a bad composition.
- The v1 key definition and persisted aggregates remain unchanged. Comparison output excludes player/match identities. Private lineage hashes cover both the reference and the actual personal comparison inputs. General-group output can be reduced to preserve the requested comparison; an actual comparison remains usable evidence even when no general top groups are returned. The unscoped internal query rejects personal comparison.

No migration, new dependency, frontend contract, key/model/quota change, history rewrite or publication is involved. Saved answers retain their original prompt and text.

## Verification and limits

Credential-free tests exercise exact-key matching outside the top list, the same champion under a different trait, stable v1 definitions, small and incompatible samples, empty/partial windows, strict bounds, scope injection, private-route rejection, output/evidence limits, lineage, and end-to-end Coach persistence. The existing recent-boards-plus-retrieval context test initially caught an oversized instruction; the prompt was shortened and the same budget test passes without increasing quotas, dropping current evidence or changing the fixture.

Final local checks: **330 API tests passed, two optional PostgreSQL tests skipped; 56 offline evaluation cases passed; Ruff lint/format and strict mypy passed**. No web source changed. Backend HTTP readiness and the running OpenAPI tool-input contract were checked separately.

The automated checks establish calculation, isolation, context and orchestration behavior. They do not establish that Gemini will consistently follow the new style or produce sound strategy. No live model call was made for this follow-up; tone and tool selection under `3.6.0` remain to be reviewed in new real answers. Approximate core grouping, missing current-patch/cost coverage and statistical selection bias remain limitations.

## Additional real case: Ahri build lookup — Coach 3.6.1

The owner subsequently supplied an actual `3.6.0` answer refusing to identify an observed build. Local inspection of that saved turn showed two successful tool calls, both using `character_id="Ahri"`, first for builds and then for champions. The snapshot stores `DA_19_Ahri`. The exact SQL filter returned `no_groups_meet_filters`; the model interpreted that empty result as fewer than twenty observations, without demonstrating the cause. Pydantic-valid arguments and known query references do not establish correct entity identification.

Repeating the same read-only build query with the canonical ID returned three eligible two-star builds with 56, 84 and 33 observations. The first, ordered by average placement, contains Jeweled Gauntlet, Rabadon's Deathcap and Spear of Shojin: 3.464 average placement, 67.86% Top 4, 17.86% first place in 56 final boards. This supports reporting an observed build, not an unconditional or causal BiS assertion. No new Riot collection or model generation was needed.

The repository now resolves an exact ID or unique stored display name within the already selected snapshot, before applying minimum counts and other filters. Resolution is case-insensitive for the stored ASCII names and supports the existing validated whitespace normalization. It does not guess prefixes, use fuzzy matching, search other sets/patches or change stored identifiers. Unknown and ambiguous characters return distinct reasons; ambiguous candidates are bounded and never selected arbitrarily. The original validated argument, resolved ID and actual groups are retained in the tool result. An explicit canonical ID has priority over an ambiguous display label.

Prompt `3.6.1` distinguishes identification failures from insufficient sample and asks for the best eligible observed build with items, stars, outcomes and count, rather than requiring a definitive mandatory item tree. The default minimum remains twenty. `coach-view.tsx` adds the fixed footer “Conclusão limitada pelas informações disponíveis.” when the model returns `evidence_status=insufficient`; it did not compose or replace the original answer. The saved answer remains unchanged.

Verification: **340 API tests passed, two optional PostgreSQL tests skipped; 56 offline cases, Ruff lint/format and strict mypy passed**. New regressions cover display-name/canonical equivalence, query/count preservation, unknown names, SQL wildcard/injection-like input, bounded ambiguity, explicit ID priority, set/patch isolation and end-to-end saved Coach evidence. The running API initially retained its old lookup while the reloader was pending. Only the confirmed AloTactics API process tree was restarted. A subsequent HTTP query using `Ahri` returned the same three builds and explicit resolution; readiness returned 200. Both HTTP checks are retained in the ignored `.artifacts/reviews/ahri-name-resolution-20261207.json`.

No migration, dependency, frontend change, quota adjustment, provider inference, publication or push occurred. The deterministic query is verified against real saved aggregates; a new real-model answer under `3.6.1` has not been generated by this check.

The owner then asked whether the fix covered every champion. A read-only exhaustive check of the current snapshot resolved all **94 distinct stored unit display names in lowercase** to their respective canonical IDs, with zero failures. Five additional running-API queries using `jinx`, `ahri`, `miss fortune`, `twisted fate` and `yasuo` returned HTTP 200 and the correct scoped identifiers. These are direct lookup checks, not generated Coach replies. Results are retained in `.artifacts/reviews/champion-plain-name-checks-20261207.json`. The existing resolver is generic; no Ahri-specific branch, manual mapping table or new model request was added.
