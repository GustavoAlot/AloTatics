# Recent-match coaching verification — 2026-12-07

## Problem and implemented scope

A privately saved successful response to a request for five recent games used whole-conversation metrics and only the latest game's snapshot. It passed reference validation while failing the requested scope. No private player identity, conversation or match records were copied into public fixtures for this change.

The Coach now recognizes a narrow explicit Portuguese recent-window request and reduces only that turn's dashboard. One bounded `get_recent_matches(count)` call returns the selected final boards and Python metrics. All other tools in that turn use the same reduced scope. Saved conversation filters and the next ordinary turn keep their original behavior.

The native registry has six read-only data tools plus terminal `finish_coaching`. Selection uses SDK allowed names while keeping declarations available across native history. Backend checks independently require the exact first batch and reject substitution/repetition. One referenced batch and one unique short observation per returned ordinal are mandatory. The backend supplies the player-visible count/metrics/placements/final-level recap. Partial windows cannot claim full grounding. Historical outputs keep optional-field defaults.

Selection remains inside the conversation's player/set/patch/queue. The 1–10-game limit and 6,500-character batch bound preserve the existing budgets. Whole unit/trait observations may be omitted with counts; games and statistical denominators are retained. Complete coverage of five games is not complete telemetry or a complete list of every unit/item.

## Actual checks

| Check | Result |
| --- | --- |
| API pytest | 253 passed; two optional PostgreSQL tests skipped |
| Added API cases | 26 parameterized cases for arithmetic, bounds, grammar, temporary scope, batch coverage, missing data and ordinal observations |
| Ruff check / formatting | Passed |
| Strict mypy | Passed, 88 application files |
| Frontend Vitest | 47 passed |
| ESLint / TypeScript / Prettier | Passed |
| Next.js production build | Passed |
| Offline evals | 55/55: 18 Coach replays, 25 retrieval/cache/lexical cases, 12 controlled guardrail cases |
| Local API/web HTTP smoke | Passed; no inference or embedding request |
| Private execution lineage audit | Verified five recent and five previous snapshots; current source digest matches. Ten legacy acquisition records remain explicitly legacy. Coach metric/semantic scoring is not part of this audit |

The SDK transport check verifies the selected native name, complete declared allowlist, automatic-call prohibition and preservation of native call IDs/signatures. Scope regressions verify one dashboard load, five recent/five previous private references, unchanged saved filters and restoration of the original sample on the next ordinary turn. Wrong count, single-game/global substitution, missing batch citation, duplicated/missing/outside ordinal notes and a grounded partial claim are rejected. Independently authored synthetic test oracles are separate from real activity.

The eight new `coach-window-v1.json` cases augment the original ten replays; they are not a benchmark of model understanding. `answer-quality-v1.json` now has eleven authored review cases. No automated semantic ratings were assigned.

## Separate real fictional-demo check

The configured `gemini-3.5-flash-lite` and Coach prompt `3.2.0` were used only with `demo-luna` and a fixed owned five-game question. No personal player data or Riot request was sent. The first explicit attempt executed the batch but received upstream HTTP 503 on the final model step; it remains failed and counted. The revised implementation retains the full native declarations while selecting eligible names. A fresh explicit attempt then succeeded. These two observations do not establish the initial 503's cause or a general availability guarantee.

The successful run made one actual batch-tool call and two model steps:

| Step | Measured latency | Supplied input / output / total tokens |
| --- | --- | --- |
| Batch selection | 1,073 ms | 2,948 / 16 / 2,964 |
| Validated final answer | 2,854 ms | 4,418 / 755 / 5,173 |

Thinking-token counts were not supplied. The actual result covers exactly five authored Set 13 ranked fixtures, ordered placements 4, 2, 6, 1, 3: average placement 3.2, Top 4 80%, wins 20%, five unique ordinal observations. All five have recorded patch 14.24. These are fictitious test numbers, not the owner's results or current-meta guidance. Quotas were neither raised nor reset, no new session was used to evade them, and no SDK retry was enabled.

An explicit **agent manual review** checked the actual question, tool passage, metrics and output. It confirmed the recut, per-game references and comparison with a noncausal caveat. Specificity remains partial because the overall answer repeats much of the per-game listing. Uncertainty remains partial because the prose does not explicitly mention a unit omitted from each of two boards; those omissions are preserved in actual tool metadata. Private answer/assessment records are in ignored `.artifacts/reviews/recent-five.*.json`, bound to question/answer/context hashes. This is one reviewed example, not human review, a controlled before/after experiment or a calibrated quality score.

## Operation and remaining limits

Reload the running app and deliberately send a new question such as “Você consegue avaliar as últimas 5 partidas?” Existing saved outputs and UUID replays remain unchanged. The response shows its actual sample, metrics, ordered placements and individual observations. The private trace retains canonical snapshot lineage without exposing player/match IDs to the model.

The recognizer is intentionally conservative and does not handle all paraphrases or multi-window comparisons. Per-index coverage cannot establish semantic accuracy of each sentence. Broader strategic answer quality, browser visual/E2E QA, live PostgreSQL and hosted behavior remain separate gates. Schema stays at `0006` with the existing ten application tables. No migration, dependency, model change, public endpoint, publication or remote push.

See [ADR 0012](../decisions/0012-scoped-recent-match-coaching.md) and [lesson 17](../learning/17-scoped-coaching.md).
