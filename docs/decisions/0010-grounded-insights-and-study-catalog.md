# ADR 0010 — Rich final observations, scoped diagnostic retrieval and controlled exercises

- Date: 2026-12-04
- Status: Implemented; real-provider semantic validation remains separate

## Problem and resulting behavior

Diagnostics previously received summary metrics and traits without detailed final units/items, and did not retrieve the curated guides. Both diagnostic plans and Coach exercise text were written freely by the model. Actual review found an exercise requiring unavailable historical decisions. Reference validation alone did not detect that semantic error.

The owner requested richer Insights, RAG in Insights, controlled exercises and answer-quality evaluation. This extends the earlier phase contracts while retaining the direct SDK foundation, local/private access and explicit generation.

## Decisions

1. Keep observations deterministic in `analytics/observations.py`: final-level distribution, average final level, recorded-unit/item counts and boards with units at least three stars. Item identifiers/names describe the same slots, so count their maximum length rather than adding them. These are records, not item-completeness, carry, cost or economy classifications.
2. Include bounded final units, stars and item records in diagnostic evidence. Disclose omitted units/items. Remove whole recent boards or whole knowledge passages when required by the existing character budget, with omission counts; preserve full-window metric calculations and private snapshot lineage. Do not truncate passage meaning silently or increase the context limit.
3. Diagnostics depend on the knowledge retrieval port. One bounded, server-owned query uses the selected set, a patch only when the entire window has one recorded patch value, and at most three observed unit identifiers. No player identity, rank, timestamps or match IDs enter it. Retrieval has an eight-second maximum and three-hit bound, with scope/size checks before model context.
4. Return a cached report before reservations/retrieval. Cache identity includes corpus/index/model/dimension/threshold/enablement identity and prompt/schema/study policy, but excludes volatile quota counts and retrieval timing. Reserve generation before retrieving so an exhausted generation budget cannot spend embeddings. Persist the actual enriched context hash and retrieval record before the one generation request, settling the checkpoint under cancellation. Embedding accounting remains separate and conservative.
5. Retrieval failure permits a clearly limited match-data-only analysis; it does not fabricate sources or hide failed embedding attempts. The player gets a short support-unavailable notice, without traces/quotas/configuration. Private report/manifest metadata retain all retrieved passages, included source IDs, actual latency, safe failure and citations. Manifest v2 carries retrieval; v1 historical manifests remain readable. Publication is still atomic with execution success.
6. Share server-authored recipes in `analytics/study.py`, an existing deterministic feature consumed by both workflows. Eligible exercises depend on available selected matches/units. Diagnostic draft schema selects IDs; Coach terminal schema selects an optional ID from its supplied catalog. A conservative explicit-request gate leaves the Coach catalog empty for conceptual questions or refusal of exercises. The backend renders exercise text, criteria and durations. Unknown/unavailable IDs and free-form task fields fail validation; previous reports/history remain intact.
7. Separate model-facing drafts from persisted/read schemas. Diagnostic prompt is `2.0.0`, Coach prompt is `3.0.0`. Existing reports/turns without new source/exercise/retrieval fields remain readable; historical free-text exercises are not rewritten. No migration or dependency is needed.
8. Add realistic quality contracts and a ten-question semantic-review bank. `scripts/review_answer.py` prepares an unscored rubric and records only an explicit owner/agent assessment bound to answer/question/context hashes. It retains supplied execution metadata and can compare explicit assessments of the same question, flagging context changes. Source-ID checks are mechanical, not semantic scores. Reviews remain private artifacts and never trigger model calls.

## Limits and alternatives

The exercise slot is deterministic; arbitrary narrative advice still requires semantic review. Intent detection is conservative and can omit a useful exercise. Valid source IDs do not prove interpretation or causal claims. Hashes bind reviewed content but do not authenticate a reviewer. No calibrated quality benchmark, automatic judge, current-meta feed, agent framework, new public endpoint or live PostgreSQL verification is claimed.

See [verification](../verification/coaching-quality.md), [learning](../learning/15-coaching-quality.md) and the prior [curation record](../knowledge/curation.md).
