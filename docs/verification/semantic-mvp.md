# Practical Coach semantics — verification, 2026-12-08

Scope: improve usable meta answers for the portfolio MVP. See [ADR 0018](../decisions/0018-equipment-semantics-and-partial-retrieval.md).
No Riot acquisition, Google generation/embedding request, quota change, publication
or historical conversation rewrite was performed in this milestone.

## Implemented behavior

- Shared reviewed champion/item/trait names are derived into the backend with
  source hashes. Raw IDs remain unchanged. Item labels explicitly distinguish
  Fúria do Cráquem from Mata-Gigantes; unique reviewed aliases include K/DA and R&B.
- Authored Set 19 equipment rules produce global and composition-scoped primary,
  secondary and tank candidate groups, plus equipment-balance groups. Ties are
  preserved; multiple primary candidates can be counted in the same board.
- Unknown match patches may use a labeled same-set static catalog for explicit
  unit costs. Explicit incompatible patches never inherit it. The old exact-patch
  lookup remains available. No rarity-to-cost inference was introduced.
- Coach 3.10 uses these views through its existing tool, numeric slots and evidence
  validation. Unsupported composition star/cost filters now fail validation.
- Partial RAG indexes combine scoped semantic/lexical ranks and deduplicate by
  document/content hash. Missing vectors are not invented or automatically created.
  Provider failures and disabled embeddings retain the local lexical fallback.

## Measured local results

1. Verified SQLite backup: `.artifacts/backups/before-semantic-mvp-20261208.db`,
   with its generated manifest. Original data were preserved.
2. Explicit private rebuild job `38b5a610-909a-4730-809a-ace9fc8dbfea` completed
   through a one-shot worker in **89,972 ms**. The worker exited after this job.
   It reused **556 games / 4,448 boards**, producing **175,054 group/window rows**.
   Statistics version 3/materialization version 4; algorithm
   `equipped-core-trait-v1-stats-v3`.
3. Published snapshot:
   `b7cc9ec70cd069279edf5fbeeaa28865eb050a17725b2e515c7af37f315eaae6`.
   Audit found SQLite integrity `ok`, zero foreign-key violations and zero invalid
   count/outcome rows. Source rows, saved conversation rows and all prior snapshot
   payloads matched the pre-rebuild backup.
4. Read-only HTTP queries returned `ok` for primary cost-four candidates, K/DA
   primary/secondary/tank candidates, equipment balance and three-record Ahri
   builds. All **94 observed unit IDs** have reviewed static costs; the report
   explicitly returns `cost_scope=reviewed_same_set` and unknown match patch.
   These checks exercise data delivery, not strategic validation of real LLM prose.
5. The real local corpus still has **20/21 indexed chunks** (`ready=false`). The
   new partial-index path uses valid vectors plus lexical coverage. Its regression
   test deliberately removes the quest document's vector, preserves semantic
   results, retrieves the missing text lexically, deduplicates and reuses the query
   cache. Complete indexing remains an explicit existing operation; no live
   embedding was consumed here.

Private measurement artifacts (ignored by Git):

- `.artifacts/reviews/semantic-mvp-http-20261208.json`
- `.artifacts/reviews/semantic-mvp-audit-20261208.json`
- `.artifacts/reviews/semantic-mvp-offline-evals-20261208.json`

## Checks actually run

- Backend: **430 passed, 3 skipped**. Skips require an optional PostgreSQL server;
  no live PostgreSQL/pgvector verification is claimed.
- Ruff lint and formatting: passed. Strict mypy: passed for 120 application files.
- Frontend: ESLint, TypeScript, production build and **55 tests** passed.
- Offline evaluations: **56/56** (19 Coach native replays, 25 retrieval cases,
  12 guardrails), process exit 0. These measure contracts/replays, not real Gemini
  conversational quality.
- Identity builder consistency and Git whitespace checks passed.
- Context regression: five recent boards plus three retrieved texts still fit the
  unchanged 24,000-character limit after optional-memory packing. The first full
  run caught a context overflow from the expanded prompt; the final instructions
  were shortened without raising that budget or dropping current observations.
- An owned native Coach replay queried an itemized cost-four candidate, rendered
  the numeric fact server-side and persisted its actual tool scope/answer.
- The running API reports readiness/schema `0009`; HTTP uses the new published
  reference. No new long-lived API/web/worker process was left running.

## Remaining limits and how to try

Reload the Coach page and start a new conversation. Try the
[ten manual questions](coach-mvp-questions.md), such as “Qual carry de custo 4
está melhor na nossa amostra?” and “Em K/DA, quem costuma ser o segundo carry?”.
The implementation is intended to support these questions; **a new real-model
answer review remains necessary** to assess relevance and wording. Provider 503s
are not resolved by these changes.

Composition keys still represent approximate equipped-unit/dominant-trait cores,
not full archetypes. Role rules cannot observe actual damage or item acquisition
order; unknown items/sets remain unclassified. Equipment balance and performance
are associations, not proof of causal item priority. Static catalog costs can lag
balance changes when the match patch is unavailable. No positioning/economy per
round, augment telemetry, global-meta coverage or automatic S tiers were added.
Browser visual testing was not part of this backend milestone.
