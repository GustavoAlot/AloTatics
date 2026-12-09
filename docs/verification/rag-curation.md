# RAG guide curation verification — 2026-12-04

## Implemented and active

Three owner-provided Markdown files produced 15 short editorial summaries, consolidating overlaps. The repeated fundamentals attachment was unchanged. The corpus now contains 20 documents/20 chunks; the original five document hashes and `paragraph-v1` policy are preserved. Source inventory, editorial omissions and patch limitations are in [curation](../knowledge/curation.md).

Categories `fundamentals` and `strategy` extend existing methodology/patch retrieval. Omitted category searches all compatible notes. Set/patch are still owned by the conversation/backend, not supplied by the model. The owner clarified that the economic example should also apply to live Set 19; its PBE origin is retained as context without an exclusive patch constraint. Exact filters remain for genuinely patch-specific sources. Source links point to the actual read-only internal notes; raw transcripts and unknown video URLs are not published or invented.

Coach prompt `2.1.1` separates guide recommendations from player facts and asks for rationale/exceptions. A discovered integration failure was fixed: default `category=None` had been persisted into a tool-argument contract allowing only string/int values. `exclude_none=True` retains the optional search behavior without invalid stored arguments. Native-loop regression tests cover omitted and explicit strategy categories and actual citation persistence.

No database migration, dependency, model change, public inference, publication or remote push. Diagnostics/Insights generation does **not** retrieve these notes in this milestone.

## Executed checks

| Check | Actual result |
| --- | --- |
| API pytest | 191 passed; two optional live PostgreSQL tests skipped |
| Ruff lint and formatting | Passed |
| Strict mypy | Passed, 80 application files |
| Frontend Vitest | 37 passed |
| ESLint, TypeScript, Prettier | Passed |
| Next.js production build | Passed |
| Combined offline evaluations | 41/41: 10 Coach replays, 19 real-vector retrieval cases, 12 guardrail cases |
| Local HTTP smoke | Passed web routes/assets, API health/CORS, demo reads/sync, saved reports/conversations and expanded knowledge state |
| Actual Gemini index | 20/20 chunks ready; 15 new summaries embedded in one incremental batch, 768 dimensions, model `gemini-embedding-001` |
| Actual retrieval | 19/19 cases passed with existing top-k 3 and threshold 0.55; compatible expected documents appeared and forbidden scopes were excluded |

The new batch recorded 1,264 ms measured latency. No input-token count was provided; it remains null. Fixed synthetic queries and curated notes, not personal match history or full transcripts, were sent by these checks. Captured real vectors live in `retrieval-vectors-v2.json`; membership/hash checks reject a changed corpus. The original v1 files remain historical. Actual eval output is ignored in `.artifacts/rag-curation-evals.json`.

## Generation and semantic review

Real demo generation with prompt `2.1.0` completed a methodology question and a direct slow-roll question. The latter retrieved and cited `slow-roll-and-stabilization`, explained interest/stabilization and acknowledged missing round history. This verifies a working source-backed path, not generalized answer quality.

Manual review also found an unsuitable exercise: it asked for moments of stabilization/interest that final snapshots cannot show and used rarity/cost language poorly. The final prompt `2.1.1` more explicitly leaves exercises empty for conceptual questions and prohibits those assumptions. Existing deterministic scope/reference controls remain in place; the prompt does not guarantee semantic compliance.

Two attempts at a combined slow-roll/Fast-8 question returned actual upstream HTTP 503 after successful retrieval. A later `2.1.1` attempt also retrieved successfully but failed with upstream 503 before a final answer. Failed requests remain reserved and recorded; no automatic SDK retry, quota reset, model switch or synthetic answer was introduced. The corrected prompt version was confirmed in actual execution records after the Windows development worker finished reloading. A successful final `2.1.1` strategy response and broader semantic evaluation remain pending.

The optional `scripts/verify_coach.py --strategy` is a fixed fictional-demo check. It requires success, citation of the slow-roll note and no unsolicited exercise; it reports failure rather than masking provider/semantic failures. Saved idempotent requests remain private in ignored artifacts.

## Owner clarification: PBE mention and live applicability

The owner clarified that the economic principle also applies to the live server. Only the artificial `patch=PBE` metadata constraint was removed from the Set 19 example. Its original text/title, source attribution, existing identifier and caveats about exceptional numbers are preserved. It now retrieves for live and unknown Set 19 patches; genuinely patch-specific sources still require an exact match, and other sets remain excluded.

The first attempted fresh embedding failed with `embedding_provider_unavailable`, consuming the last reserved request in the local 20-call window. The failed record was preserved. Because the final change only affects scope metadata, a deliberate offline operation verified the complete unchanged embedding input and the persisted real vector against the previous capture, then copied that existing vector under the new document hash with the API stopped. It made zero provider calls and changed no quota records. The private operation record is `.artifacts/set19-scope-metadata-reindex.json`; no vector was simulated or generated from fixture code.

The API was restarted and reports 20/20 chunks ready. All 19 live ranking/scope cases passed with cached query vectors, including the two converted positive cases for live/unknown patches. The real-vector fixture was deliberately recaptured from actual persisted rows. The current suite has 15 positive lookups and four exclusions. Backend checks remain 191 passes with two optional PostgreSQL skips. The local embedding quota is still 20/20: uncached new queries must wait for the rolling window or an owner-authorized limit change. No limit was raised or reset.

## Limits

These are small fixed regressions, not a statistical benchmark, complete factuality check or broad injection-resistance proof. Unknown-patch Set 19 guides are attributed examples, not verified current-meta recommendations. Final-board data cannot establish historical economy, transitions, rerolls, positioning or lobby contestation. No visual/browser change was attempted; existing real-browser, hosted and live PostgreSQL release gates remain separate.
