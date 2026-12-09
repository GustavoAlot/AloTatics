# ADR 0018 — Practical equipment semantics and partial retrieval

- Date: 2026-12-08
- Status: Implemented; real-model answer quality remains a separate manual check
- Extends ADR 0017 without changing the worker, storage engine or access boundary.

## Decision

Keep the existing approximate v1 composition key. Its alphabetic tie-break is a
grouping convention, never a carry classifier. Add exercised `champion_roles`,
`composition_roles` and `composition_balance` aggregate views in the existing
materialization pipeline. Statistics version 3/materialization version 4 publish
a new snapshot; historical answers and published snapshots are preserved.

`players/item_roles.py` owns an authored, versioned Set 19 policy for standard
item families. Damage includes offensive casting/mana equipment; defense includes
survivability equipment; hybrid contributes to both. Utility, components and
unknown items do not determine a role. Unknown artifacts, emblems and unsupported
sets remain unclassified. This is an inspectable heuristic, not official item
classification, combat damage measurement or a model-generated verdict.

The highest positive offensive-item count identifies primary candidates; the
next distinct positive count identifies secondary candidates. The highest positive
defensive count identifies tank candidates. All ties survive, regardless of stars
or identifier order. One unit may qualify for multiple roles. Aggregate rows count
each candidate at most once per board; multiple primary candidates may coexist.
Equipment balance compares offensive and defensive counts with a one-item margin;
hybrid items count on both axes. It is unclassified when neither axis has evidence
or unknown records outnumber classified axis contributions. No observed association
proves what the player should build first.

## Identity and static costs

`scripts/build_game_identity.py` derives backend names and source hashes from the
already reviewed web catalogs. It does not fetch external content. Read-model
labels are translated while canonical IDs, grouping keys and raw observations
remain intact. Exact/unique reviewed aliases are scoped to the snapshot; unknown
and ambiguous names never broaden a query. Item labels distinguish Kraken's Fury
from Giant Slayer explicitly.

The exact-patch `unit_reference` contract remains available. A new, explicit
`reviewed_unit_reference` policy permits the most recent reviewed **same-set**
static catalog only when the match patch is unknown. An explicit incompatible
patch never falls back. Costs still use an official captured `cost` field, never
rarity. Reports label `cost_scope=reviewed_same_set` and preserve unknown match
patch status. The catalog hash includes identity data and equipment policy, so
changing them requires explicit rebuilding. This deliberately relaxes the old
unknown-patch cost restriction for a useful portfolio MVP without inventing patch
compatibility. Source metadata can lag balance changes.

## Retrieval and orchestration

An incomplete index no longer disables valid vectors. If some compatible vectors
exist, search combines semantic and lexical ranks using reciprocal rank fusion
(`1 / (60 + rank)`); equal document/content hashes are deduplicated. Each returned
hit retains its actual method and score; lexical scores are never treated as
cosine similarity. Both branches apply the same set/patch/category scope. No vectors
means the existing lexical fallback; provider failures retain that fallback too.
Explicit indexing remains atomic, incremental and quota-controlled. No document
is embedded automatically by a search.

Coach 3.10 uses the existing allowlisted `get_meta_reference` tool rather than adding
redundant tools/frameworks. Its prompt describes these views, official item labels
and static-cost scope. Numeric slots, evidence checks, snapshot pinning, quotas,
context budgets and deterministic delivery fallback remain in force. Unsupported
composition star/cost filters now fail validation rather than masquerading as an
empty sample.

## Boundaries and alternatives

### Reroll candidate filter — Coach 3.11, 2026-12-09

`MetaQuery.strategy=reroll` is exercised by `builds` and `composition_builds` only.
It selects existing cost-one/two/three, three-star groups with at least three item
records; conflicting cost/star/item/view arguments fail validation. It includes
defensive builds, since tank upgrades are relevant too. These are observed
candidates, not a new archetype classifier or proof of interest-preserving play.
The query uses existing stored aggregates, so no source ingestion or rebuild is
necessary. Mixed-cost teams require contextual interpretation rather than a
fabricated fixed roster or observed level-timing claim.

The prompt requests concept and candidate queries together. Numeric fallback
recognizes explicit slow-roll/slow-row/reroll wording, retains only compatible
build evidence and preserves original group indices. If its latest reference is
general/incompatible, it returns an insufficient-evidence explanation without an
unrelated composition ranking. It never revives an earlier query or bypasses
source/URL validation. Star counts now have their own verified integer slots.

### Cost delivery follow-up — Coach 3.10.1

The real Jinx query returned `cost=4`, but `cost` was absent from the numeric-fact
allowlist. Its explicit slot reproduced a rejection, and generic fallback omitted
the available cost. Add this catalog field to the existing scoped claims contract
and format it as an integer. Missing, Boolean, fractional and out-of-range values
remain unavailable; stars/rarity are never substitutes. Fallback includes the
verified cost when supplied by its current query. This is an answer-delivery fix;
no new tool, acquisition, materialization, migration or model retry is needed.

No automatic S tiers, causal deltas, forced unique carries, mandatory BiS labels,
positioning telemetry, augment recommendations or complete archetype classifier.
Jaccard clustering and a learned role classifier need separate evidence and
evaluation. See the [verification record](../verification/semantic-mvp.md) and
[manual question set](../verification/coach-mvp-questions.md).
