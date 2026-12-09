# Numeric answer delivery — 2026-12-08

## Observed failure and correction

The owner's saved Vayne build query returned valid materialized groups, but the final answer was rejected with `coach_invalid_numeric_claim` under Coach `3.8.0`. The old validator compared declared values, snapshot/group hashes, window and references exactly. The rejected draft was not persisted, so the historical evidence does **not** establish which field diverged or whether rounding caused that particular rejection. A separate later attempt received an actual provider HTTP 503; these are different failures.

Coach `3.9.0` changes the current generation protocol:

- Each returned meta group receives a short current-turn `fact_prefix`, such as `m1g1`. This annotates the tool result without changing source IDs, statistics or snapshot hashes.
- The model can write `média {{m1g1.average_placement}} em {{m1g1.board_count}} observações`. `coach/facts.py` resolves these explicit slots from successful current-turn queries cited by the answer. It renders `média 3,31 em 29 observações` and persists exact canonical numeric claims itself. The model no longer receives the long-hash/value-copy field in the terminal declaration.
- Percentages receive `%`, counts remain counts and placement values are displayed with two decimal places and a Portuguese decimal separator. The exact supplied metric remains in private audit metadata. Arbitrary prose numbers are not searched/replaced.
- Unknown references, absent metrics, malformed slots and uncited tool data remain invalid. Group prefixes supplied in tool data are not trusted for resolution: backend references are reconstructed from the actual tool ID and returned group order. A permissive floating-point tolerance or nearest-group/name substitution was not introduced.
- If final numeric validation still fails and the latest meta query has usable groups, the rejected interpretation is discarded. `coach/fallback.py` presents up to three groups and their verified mean, Top 4 and observation count, in the actual query order, with an explicit explanation that the interpretation was not confirmed. It never reuses rejected prose. Item identifiers are formatted conservatively rather than guessed into Portuguese item equivalents.
- The delivered answer records `answer_origin=verified_reference`; the turn records `numeric_fallback_reason`. The actual generation execution remains failed with its real validation code, usage and latency. Delivering verified data does not fabricate a successful model execution, perform a retry, refund a reservation or consume another provider call. Repeated UUID sends reuse the saved result.
- This fallback is limited to numeric validation. It does not replace source/URL/security validation, revive an earlier query when the latest reference query is unavailable, or substitute for an explicitly requested personal match-window review. Without usable reference evidence the existing failure remains. HTTP 503, quota and other provider failures keep their existing behavior.

The existing private Coach schema accepts old canonical claims for backward compatibility; their exact-value and scope checks remain. New answer metadata has defaults for historical records. Existing saved conversations were not rewritten. This still does not prove item naming, the correctness of every prose sentence, strategic quality, causal reasoning or completeness of model-declared facts.

## Actual verification

- Backend: **415 passed**, three optional actual PostgreSQL tests skipped locally. Fifteen new cases cover rendering, exact stored values, unknown/uncited/group/metric/old-tool references, hostile prefix annotations, safe rejection metadata, normal delivery, fallback, execution accounting, idempotency, persistence and preservation of evidence/URL guardrails. After tightening the latest-query scope, the 20 numeric/context cases also passed.
- Ruff lint/format and strict mypy passed. Existing context regressions retain the 24,000-character maximum, requested match coverage and whole retrieved passages; budgets were not increased.
- Frontend: ESLint, TypeScript, all 55 tests and production build passed. Player screens receive readable answer text; private provenance remains backend metadata.
- Existing offline evaluations: 19 Coach/window, 25 retrieval/resilience and 12 guardrail cases passed. These remain orchestration/retrieval checks, not a new real-model semantic evaluation.
- Read-only replay of the actual saved failed numeric turn: three build groups and **nine canonical claims** passed validation; the rendered leading example was `Média 3,31 em 29 observações.` The replay output is private under `.artifacts/validation/numeric-delivery-saved-trace.json`. No new model call was made, and the original failed conversation stayed unchanged. This demonstrates the fallback on those stored tool results, not that a future model will always choose the right facts.
- The already-running local API returned readiness schema `0009`; its OpenAPI included `answer_origin`, `numeric_fallback_reason` and the 24-claim audit limit, confirming the updated HTTP types were loaded. No background API/worker was started by this fix.

## Reproduce

### Explicit unit cost follow-up — 2026-12-08

The owner's saved “a jinx é um custo 4?” query contained `cost=4`; the final
execution recorded `coach_invalid_numeric_reference`, followed by verified
fallback that displayed only placement/rates. The rejected model text is not
retained, so its exact slot is not claimed. Independently, rendering the supported
query's `{{m1g1.cost}}` reproduced the same error because the cost field was absent
from the fact allowlist.

Coach 3.10.1 adds cost to the existing exact-scope validation/rendering contract,
formats an explicit bounded integer as `4`, and includes it in fallback rows.
The prompt and terminal tool description show the cost slot and direct cost
lookup. It does not relax evidence, unknown-value, snapshot or numeric equality
checks. This change applies to future sends; no saved answer was rewritten.

Actual checks: 443 backend tests passed, with three optional PostgreSQL skips;
61 targeted numeric/semantic/context/grounding tests and all 56 offline evaluation
cases passed. Ruff lint/format and strict mypy passed. The
owned Jinx replay covers normal native delivery, failed-slot fallback, persisted
canonical cost claims and the unchanged two-generation-step budget. The new cost
tests cover zero and upper-bound catalog costs, unknown/invalid values, and
rejection of a mismatching declared value.

A read-only replay over the actual saved tool results rendered `Sim, Jinx custa
4 de ouro.`, validated its canonical claim and four fallback claims, and confirmed
that fallback includes the cost. Evidence is retained privately in
`.artifacts/validation/cost-delivery-saved-trace.json`. Running API OpenAPI includes
the new cost metric. No live Google/Riot requests, quota changes, reference rebuild,
migration or new background process were involved. This is not a real-model prose
evaluation.

```powershell
.venv/Scripts/python.exe -m pytest apps/api/tests/test_numeric_delivery.py apps/api/tests/test_coach_context.py -q
.venv/Scripts/python.exe scripts/evaluate_all.py
```

With the local API running, send a **new** Coach message. The web creates a new request UUID; old saved failures retain their original result. Restart the API if its development reloader has not picked up the Python changes. Reprocessing statistics or restarting the reference worker is not required for this answer-generation change. No live Riot/Google validation was performed, no quota/configuration/key/model was changed, and no migration, publication or remote push was needed.
