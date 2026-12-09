# Slow-roll knowledge and candidate selection — 2026-12-09

The owner asked to fix a slow-roll question that received general popular
cost-four compositions, and supplied an explanation of interest-preserving play,
usual cost/level targets and mixed-cost carry/tank upgrades.

## Changes and limits

Two short knowledge notes add that explanation and a sourced historical official
principle. They are general strategy material, not a current odds table or a meta
ranking. Their authorization, attribution, review date and citation links are
preserved. Existing recorded texts/vectors were not rewritten.

The existing meta tool now accepts `strategy=reroll` on build views. Its SQL
selection requires explicit cost 1–3, three stars and at least three item records;
unknown costs, contradictory filters and unsupported views cannot silently broaden
the result. Defensive itemization is eligible. A result is an observed candidate:
duplicators or other mechanics can produce the same final board, final level does
not show when rolls happened, and three records do not prove three completed
items. Minimum samples, compatible reference selection, queue/set/patch scope and
actual numeric outcomes are unchanged.

Coach 3.11 requests concept and candidate retrieval together, then can inspect
contextual builds within the existing three-model-step/four-tool budget. Verified
star slots use explicit integer fields. Its emergency numeric fallback recognizes
explicit reroll wording; incompatible general evidence yields an insufficient
explanation instead of an unrelated ranking. Compatible candidate filtering keeps
the source group's original fact index. Item display uses reviewed labels when
available. This is not a general intent classifier or a complete composition lab.

## Actual verification

- **453 backend tests passed**, with three optional PostgreSQL skips. Ruff lint,
  formatting and strict mypy passed. New owned-cohort cases cover low/high/unknown
  costs, stars, item counts, tanks, contextual scope, contradictory filters,
  original fact indices, safe fallback and bounded native orchestration/citations.
- **59 offline cases passed**: 19 native Coach replays, 28 retrieval cases and
  12 guardrails. The 20-document recorded real-vector baseline remains unchanged;
  the added notes have reviewed hashes and explicit lexical cases. No fabricated
  vectors or generated-answer quality scores were added.
- The general recent-board/retrieval packing regression still passes with a
  24,000-character budget after shortening repeated prompt instructions. The full
  reroll-guide/contextual-build replay uses the owner's separately configured
  **48,000-character** budget; its three model steps and three tools are simulated,
  not billed/live generation.
- One explicit real document-embedding batch indexed three pending chunks and
  reached **23/23 ready**. Actual model: `gemini-embedding-001`; measured latency
  **1,276 ms**; the SDK supplied no token count, so none is inferred.
- Two real semantic query checks retrieved `reroll-cost-stars-levels`; the original
  misspelled question also retrieved the official concept and Renata/Nasus guide.
  Only fixed strategy text was embedded; no conversation/player history was sent
  by these checks. These new vectors were not silently inserted into the recorded
  offline benchmark.
- Read-only HTTP selection over the existing 556-game reference returned eligible
  three-star Seraphine (cost two, 21 observations), Jax (cost two, 29) and Neeko
  (cost one, 35). These counts are exact-build observations, not whole-archetype
  sizes. They do not establish a universally best slow-roll composition.
- A read-only replay of the owner's actual failed tool trace now omits its
  unrelated Ahri/Jhin/Graves ranking and reports insufficient strategy evidence.
  The saved historical answer remains intact. Numeric fallback is still limited
  to its original failure class and cannot bypass evidence/URL failures, use an
  earlier query over a newer unavailable one, or replace a requested personal
  match-window review.

Private artifacts:

- `.artifacts/validation/reroll-offline-evals-20261209.json`
- `.artifacts/validation/reroll-live-checks-20261209.json`
- `.artifacts/validation/reroll-saved-trace-20261209.json`

No Riot collection, reference rebuild, migration, quota change, publication or
new background server was needed. No real text-generation check was performed;
the relevance and wording of a fresh Coach reply remain a separate manual check.
Send a new message to use this flow; existing history is not regenerated.
