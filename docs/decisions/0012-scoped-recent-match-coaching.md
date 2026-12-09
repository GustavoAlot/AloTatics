# ADR 0012 — Exact recent-match windows in coaching

- Date: 2026-12-07
- Status: Implemented and validated with a fictional-demo provider call

## Problem and resulting behavior

A saved successful answer to a five-game review request used the entire conversation's metrics and detailed only one match. Existing evidence validation proved those tool references existed, not that they covered the requested games. Individual snapshot calls also made multi-game review expensive under the existing four-tool budget.

## Decisions

1. Recognize a small explicit Portuguese recent-window grammar in `coach/window.py`: numeric or one-to-ten written counts around “últimas partidas/jogos” and “partidas mais recentes.” Ambiguous distinct counts, obvious preceding refusals and unsupported phrasing do not silently receive an inferred window. This is deterministic scope extraction, not general language understanding.
2. For a recognized request, reduce only the current turn's count to the minimum of the request, ten and the conversation limit. The player, set, patch and queue remain server-owned. Build one dashboard from one repository load, with a matching recent/previous private manifest. Never mutate saved conversation filters. Leave old conversation answers out of this fresh explicit-window context; record the actual omission count.
3. Add the sixth read-only data tool, `get_recent_matches(count)`. It returns deterministic Python metrics plus ordinal final-board observations for at most ten games from that authorized dashboard. No identity, match IDs, rank, timestamps, unit purchase costs or round-by-round decisions enter its payload. Display labels are identifier formatting, not translated/official game-name enrichment.
4. Keep the existing tool-result and turn limits. Bound the batch data to 6,500 serialized characters, dropping whole unit/trait observations with omission counts, never games or denominators. Include at most eight units, three item records per unit and three active traits before further size reduction. Exact stored snapshots are unchanged.
5. Keep the complete native declaration registry while selecting the eligible next function names with the SDK's existing `allowed_function_names` mechanism. Force the first native call to the exact batch for a recognized request. After a successful batch, forbid a second batch in the same turn while allowing existing detail/knowledge tools. Backend checks independently reject wrong count, replacement with summary/single-game tools and repeated batches. This uses the direct SDK and bounded native loop; no framework or automatic retry.
6. Require a referenced successful batch and one unique structured observation for every returned game index. Reject missing, duplicated or outside indices. A partial window must use `evidence_status=insufficient`. Compute `match_window` counts, metrics, placements and final levels on the backend; the model cannot supply/overwrite them. The player sees that recap and per-game notes alongside the generated summary.
7. Persist actual scope and output in existing turn JSON with optional fields/defaults, preserving historical readers and UUID idempotency. Hash the actual context and declarations per step; keep actual tool traces, usage, timeouts, conservative reservations and local-only routes. No migration, dependency, new public route, quota reset or provider-model change.

## Limits and alternatives

Index coverage is mechanical, not proof that the prose correctly interprets every board. “Complete” describes the requested number of games, not completeness of each board's observations. Unknown patches and mixed-patch caveats still matter. Counts above ten produce an explicitly partial result; simultaneous/comparative requests involving several different windows are outside this recognizer's contract.

Prompt-only routing would retain the demonstrated scope error. Five independent snapshot calls would exceed the default tool budget and would still lack a deterministic five-game summary. Raising budgets, adding a separate agent framework or rewriting the saved conversation scope would create unnecessary consumption or continuity problems.

The initial real check ended in upstream HTTP 503 after the batch. A fresh explicit check with full native declarations and restricted eligible names succeeded; this does not establish the cause of the initial 503. See [verification](../verification/recent-match-window.md), [lesson 17](../learning/17-scoped-coaching.md) and the [official SDK reference](https://googleapis.github.io/python-genai/).
