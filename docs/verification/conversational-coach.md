# Conversational relevance review — 2026-12-07

## Actual saved failures

The owner asked twice whether their compositions were in the meta. Both successful `3.3.1` replies used only `get_recent_matches(5)` and returned a compulsory report. The second reformulated question had one successful prior memory pair, so this was not a completely missing conversation-history problem. Neither turn retrieved knowledge or a meta reference.

The answers substituted favorable performance for the requested classification. One described second-place finishes as victories despite the returned zero win rate; the other introduced unprovided unit costs. These outputs were explicitly reviewed as failed relevance/grounding, with partial specificity/uncertainty and no requested exercise. Private hash-bound records are `.artifacts/reviews/conversation-quality-before-1.json` and `-2.json`. No identity, private transcript or match fixture was added to Git or replayed to Google.

## Changes and deterministic verification

See ADR 0014. New batches include Python-calculated placement counts. A controlled `[2,4,4,2,2]` fixture gives zero wins, three second places and 100% Top 4. Reading a batch no longer forces unsolicited per-game presentation; explicit five-game coverage remains required. Follow-up memory and truthful reference-coverage data are verified. Full single-snapshot data retain rarity in storage while omitting it from model input. UI tests check answer-first ordering and distinguish missing coverage from automatically claiming a small sample.

- Full API: **291 passed, 2 optional PostgreSQL skips**.
- Frontend: **52 passed**; lint, types, formatting and production build passed.
- Offline evaluations: **56/56**, consisting of 19 Coach/window cases, 25 retrieval and 12 guardrail cases. The new generic-batch case supports a brief insufficient answer without a mandatory report.
- Ruff lint/format and strict mypy passed; no migration/dependency/model/key/quota change.

## Actual provider checks and semantic review

All checks used the existing fictional Set 13 demo, local default session, ordinary persistent limits and the configured `gemini-3.5-flash-lite`. No Riot request or personal conversation/history was sent. SDK retries stayed disabled. The initial `3.4.0` attempt selected pattern/retrieval tools successfully and then received Google HTTP 503; its reserved attempts remain in the database and `.artifacts/reviews/conversational-demo-initial-503.json`. It is not counted as a successful answer.

A separate bounded manual attempt completed two `3.4.0` turns: an initial meta question followed by a reformulation. Both led with the inability to confirm current-meta membership and returned `match_window=null`, empty notes and `evidence_status=insufficient`. The follow-up retained one memory pair. Both still made unnecessary searches and used technical wording. A `3.4.1` clarification in the same conversation retained two memory pairs, performed one knowledge lookup and completed.

| Successful turn | Steps | Measured latencies (ms) | Supplied input/output tokens per step |
| --- | ---: | --- | --- |
| Meta question (`3.4.0`) | 3 | 1046 / 2238 / 6953 | 2687/16, 4210/18, 4829/349 |
| Reformulation (`3.4.0`) | 3 | 1336 / 939 / 1414 | 2842/16, 4365/22, 4630/264 |
| Clarification (`3.4.1`) | 2 | 1918 / 4626 | 2984/22, 4530/295 |

Exact demo outputs and explicit agent rubric judgments are in `.artifacts/reviews/conversational-demo-after-{1,2,3}.json` and `conversation-quality-after-{1,2,3}.json`. Relevance was judged improved in these examples. Specificity stayed partial because of jargon and redundant retrieval; the final clarification's grounding/uncertainty were also partial because it overstated round-by-round transitions as a prerequisite to compare meta. No generalized numeric quality score is inferred.

Before uses a real Set 19 profile; after uses a fictional Set 13 profile, different questions and changed prompts. This is not a controlled comparison of prompts/models and does not establish broad strategic accuracy. The corpus still lacks an implemented verified current-meta feed; guide knowledge/local statistics cannot replace that reference. Browser visual/E2E and actual PostgreSQL were not run for this change.
