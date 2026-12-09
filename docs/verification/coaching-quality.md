# Coaching quality implementation verification — 2026-12-04

## Delivered behavior

The four owner-requested changes are implemented: richer diagnostic final-board observations, bounded scoped RAG in Insights, server-owned structured exercises for Insights/Coach, and reproducible quality checks plus explicit semantic review. See [ADR 0010](../decisions/0010-grounded-insights-and-study-catalog.md).

`analytics/observations.py` computes full-window descriptive counts/levels in Python and exports bounded final units/items without `rarity` or inferred costs. The diagnostic catalog retains identity exclusion, sample/queue/set/patch boundaries and comparison denominators. Omitted contextual records do not change metric denominators or private recent/previous lineage.

`diagnostics/retrieval.py` performs at most one server-owned search per uncached request, using an observed set, only an unambiguous recorded patch, and bounded unit identifiers. Retrieval time, error/status, actual hits and included IDs are persisted privately. Only supplied current passages can support source IDs. Model-supplied URLs remain rejected. When retrieval fails, match-data analysis and saved reports remain usable; the UI plainly identifies absence of supporting texts.

Generation reservation precedes retrieval. A cache hit consumes neither generation nor embedding calls. Cache identity changes with reviewed corpus/index/model/dimension/threshold configuration. The checkpoint settles before model execution, so cancellation preserves conservative accounting and actual input lineage. Manifest v2 is compatible with historical v1 reading; report publication remains atomic.

Raw `DiagnosisDraft`/`CoachAnswerDraft` select recipe IDs. `analytics/study.py` checks data availability and renders the task; free-form task fields and unavailable IDs are rejected. Conceptual Coach questions receive no exercise catalog unless explicitly requested. Legacy saved outputs remain readable through defaults. The player layout/navigation is preserved; no evidence/debug panel was added.

## Actual credential-free results

| Check | Result |
| --- | --- |
| API pytest | 210 passed; two optional live PostgreSQL tests skipped |
| New backend regressions | 19 cases covering enriched context, scoped/cached/failed retrieval, actual citation persistence, free-form/unknown exercises, explicit request/refusal, context bounds, cancellation, quota ordering and review binding |
| Ruff check and formatting | Passed |
| Strict mypy | Passed, 84 application files |
| Frontend Vitest | 41 passed, including historical/new AI output compatibility |
| ESLint / TypeScript / Prettier | Passed |
| Next.js production build | Passed |
| Existing offline evals | 41/41: 10 Coach replays, 19 recorded real-vector retrieval cases, 12 guardrail cases |
| Local API/web smoke | Passed; 16 API paths remain, new report contract is active, and the actual legacy demo report reads HTTP 200 with `stale=true` |

Core integration checks use controlled generation/retrieval providers against actual application workflows and isolated SQLite. They do not claim real-model tool selection or semantic improvement. No new Riot, Gemini generation or embedding request was made for this milestone. Existing provider limits were not raised/reset. Final saved-report rendering and local HTTP smoke are distinct from real-provider generation and browser visual QA.

## Semantic review, without invented scores

`answer-quality-v1.json` defines ten authored questions/scenarios with expected behavior. `scripts/review_answer.py` creates pending criteria for relevance, grounding, specificity, actionability and uncertainty. It does not assign ratings. Explicit assessments bind case, answer, actual question and context hashes; actual supplied execution metadata stays attached. Comparison requires explicit assessments of the same question and flags changed context.

The workflow was exercised on a previously saved actual fictional-demo slow-roll answer from prompt `2.1.0`. An **agent manual review**, not an owner/human review, recorded that its explanation matched the retrieved reserve/stabilization note but its unsolicited exercise required unobserved historical moments and confused rarity/cost. Actionability was marked failed, with partial grounding/uncertainty. Private artifacts are under `.artifacts/reviews/slow-roll-before.*.json`; no conversation text/review was committed. This is one reviewed counterexample, not a representative benchmark or proof of improved new-model output.

New structured-task regressions reject that class of free-form task. Free answer prose can still contain mistakes: the semantic rubric and live checks remain necessary. No before/after quality score is fabricated. A real generation check for diagnostic `2.0.0` and Coach `3.0.0` remains pending until an authorized provider check is appropriate; the embedding quota was already exhausted before this milestone.

## Operation and remaining checks

Existing saved reports/conversations are retained. To request new behavior, reload the player app and explicitly generate an analysis or send a new Coach message. Old successful outputs are not rewritten; old UUID sends remain idempotent. When knowledge is unavailable, the analysis explains its historical-data-only basis. Technical retrieval/exercise validation records remain in private APIs/database/docs.

The schema stays at `0006`, with the same ten application tables. No public inference, publication, remote push, new paid service or dependency. Live PostgreSQL, browser visual/E2E QA, hosted operation and broad semantic evaluation remain separate gates.
