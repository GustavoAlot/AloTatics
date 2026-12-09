# Retrieval resilience verification — 2026-12-05

## Implemented behavior

Embedding query-cache keys now normalize Unicode NFC, case and whitespace while retaining accents, punctuation, numbers and word order. An exact old raw-query key can be aliased with its original vector and creation time; TTL remains 24 hours and the cache remains capped at 256 records. Model/dimension/policy isolation and conservative quota accounting remain active.

Diagnostic retrieval chooses up to three recent observed unit identifiers by equipped-item records, stars and distinct-board presence. It does not infer cost, carry, role or decisions. The same bounded selected scope and identity exclusion remain.

When eligible semantic indexing is incomplete or embeddings are disabled, busy, unavailable, quota-blocked or yield no hits, the same reviewed scope-compatible chunks support deterministic local word matching. Results explicitly distinguish method/provenance and lexical score from cosine similarity. Current document/chunk hashes prevent old vectors or text from being substituted. Provider failures remain recorded/counted; no automatic retry or quota adjustment was added.

A short original summary of [Riot's official Set 19 introduction](https://teamfighttactics.leagueoflegends.com/en-us/news/media/tft-set-19-prismatic-tour-overview/) was added with attribution, review date and limits, explaining champion unlock quests versus Prismatic Quests. The manifest has 21 documents/chunks. Twenty have the previous recorded real-vector baseline; the new note works lexically and still awaits explicit embedding when normal quota allows. No current balance or complete unlock-condition coverage is claimed.

## Actual credential-free checks

| Check | Result |
| --- | --- |
| Full API pytest | 222 passed; two optional PostgreSQL tests skipped |
| Ruff check / format | Passed |
| Strict mypy | Passed, 86 application files |
| Frontend Vitest | 42 passed |
| ESLint / TypeScript / Prettier | Passed |
| Next.js production build | Passed |
| Offline evaluation | 47/47: 10 Coach replays, 20 recorded-semantic/cache cases, five current-corpus lexical cases, 12 controlled guardrail cases |
| Normal API/web HTTP smoke | Passed, including persisted demo metrics/detail, saved report/conversation reading, static assets, retired routes and 21-note knowledge state; no model request |
| New diagnostic lineage audit | Verified 20 pinned snapshots and recomputed metrics; 20 legacy acquisition records remain explicitly legacy. Current-source digest differs after the final lexical summation-order edit, and is reported as such |

Regressions exercise cache equivalence after restart, legacy expiry preservation, meaningful query differences, provider failure with reservation retained, official-source local availability, wrong-set exclusion, irrelevant-query emptiness, observed-unit ordering and native exercise-schema restrictions. Tests retain existing atomic indexing, exact set/patch/model/dimension/hash isolation, cancellation, report preservation and privacy checks.

`retrieval-resilience-v1.json` explicitly pins the reviewed extension hash. The semantic replay still validates all 20 baseline document hashes and vectors; it cannot silently treat a lexical fallback as a semantic cache hit. Live fixture capture rejects incomplete indexes. The new note's vector was not fabricated, the fixture's expected semantic results were not changed, and all offline providers remain credential-free.

## Separate real-provider checks, fictional demo only

The owner's previously authorized fictional-demo validation was used. No personal player snapshots or Riot requests were sent. The configured model was `gemini-3.5-flash-lite`; no model selection/configuration or quota limit was changed.

1. Coach `3.0.1` retrieved a source but its final call selected an exercise absent from the turn's empty catalog. Validation rejected it as `ai_invalid_exercise`. Both actual generation attempts remain accounted for. This exposed a mismatch between the restricted context and the broadly advertised native schema.
2. The native terminal declaration now omits the exercise property for an empty catalog and restricts IDs otherwise. Actual declarations are included in input lineage; backend output validation still rejects incompatible choices. Context-size accounting uses the broader declaration conservatively. A fresh explicit Coach `3.0.2` check of the same fixed slow-roll question succeeded with `search_knowledge`, an actual cached semantic query vector, the `slow-roll-and-stabilization` citation and no unsolicited exercise. Its two measured model steps were 3,447 ms and 4,137 ms; supplied usage was respectively 2,647 input / 23 output / 2,670 total tokens, and 3,929 input / 649 output / 4,578 total. Thinking tokens were not supplied.
3. A fresh diagnostic `2.0.1` succeeded for the 20-match fictional demo: 3,860 ms and supplied usage 3,952 input / 843 output / 4,795 total tokens. The actual retrieval reason was `embedding_budget`, method `lexical`, with no query-embedding request. The bounded final context included the authored final-board review and slow-roll passages; persisted citations include only sources actually used by the report. The exercise selected an eligible backend `review_sample` recipe.

The actual successful slow-roll answer was manually reviewed by the agent, not the owner, against the saved question, passage and answer. It explained the reserve, level-dependent plan, stabilization exception and missing historical execution without the old unsupported task. The private comparison with the earlier `2.1.0` answer binds hashes and explicitly reports `same_context=false`; it is not a controlled model benchmark or general quality score. Literal source hashes in the model's prose remain a readability limitation. The diagnostic check establishes generation, retrieval and validation; its generic judgments and tentative patch explanation were not accepted as a calibrated semantic evaluation.

Private real-check/review artifacts remain in ignored `.artifacts/reviews/`, with actual tokens, latency, prompts and provenance. They are not public fixtures. No private model reasoning is stored. Failed calls were neither erased nor refunded. The application remains useful without new embeddings, while generating new answers still requires its normal generation budget/provider.

## Operation and remaining limits

Reload the running player app and explicitly request a new analysis or send a new Coach question. Saved historical outputs remain unchanged, and reusing a request UUID returns the saved result. The new official note is eligible only for Set 19; the Set 13 demo must not receive it.

Use the existing private explicit indexing command when normal embedding quota is available. Verify `GET /api/knowledge` reports complete indexing before deliberately recapturing/reviewing `retrieval-vectors-v2.json` and rerunning evals. An incomplete eligible index intentionally uses lexical retrieval across all eligible current notes rather than excluding an unembedded addition. No quota bypass or background provider activity was introduced.

Schema revision stays `0006` with ten application tables. No migration, dependency, public endpoint, publication, remote push or new paid service. Live PostgreSQL/pgvector, browser visual/E2E checks, hosted operation and a broader reviewed semantic answer set remain unverified. See [ADR 0011](../decisions/0011-resilient-curated-retrieval.md) and [lesson 16](../learning/16-retrieval-resilience.md).
