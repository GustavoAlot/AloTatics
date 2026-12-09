# ADR 0011 — Query equivalence, observed-unit selection and local retrieval fallback

- Date: 2026-12-05
- Status: Implemented; one new note awaits explicit semantic indexing

## Problem and resulting behavior

Equivalent capitalization/spacing consumed separate query embeddings. Diagnostic retrieval selected unit IDs in snapshot order. Exhausted embedding quota removed knowledge support even though approved local texts were available. A real-provider check also exposed an optional-exercise contract that advertised choices when the turn's catalog was empty.

## Decisions

1. Version query equivalence as `nfc-case-whitespace-v2`: Unicode NFC, collapsed whitespace and case folding. Keep accents, punctuation, numbers and word order. Cache identity still includes the model and dimension. Embed the actual first query; this is a deliberate reuse policy, not a claim that separately computed vectors would be identical. Retain the 24-hour TTL and 256-entry bound. An exact legacy raw-key match can be aliased lazily with its original timestamp/vector; hashes cannot recover unseen legacy spellings.
2. Rank diagnostic query units by observed equipped-item records, stars and distinct-board presence, with canonical-ID tie breaking. Bound to three units from the three recent boards. Do not classify carry, price, role or economic decisions, infer cost from rarity, or change stored snapshots. The query remains server-owned and scoped.
3. Reuse the reviewed manifest and current chunk policy for deterministic lexical fallback. Apply the same set/patch/category eligibility first. Use weighted token overlap, title weighting and conservative minimum overlap, bounded by existing top-k. Invoke it for incomplete indexes, disabled/busy embeddings, recorded provider/quota failures, or no semantic hits. Current text/hash identity excludes stale passages. This is fallback, not score fusion or a second embedding request.
4. Return explicit provenance: `method=lexical`, `retrieval_method=lexical`, `similarity=null`, a separate `lexical_score`, no embedding model/dimension, and a safe fallback reason. Preserve actual failed embedding reservations and all quota/cooldown controls. Prompts distinguish lexical overlap from semantic confidence. Legacy semantic records remain readable through defaults.
5. Add one short original official-source summary about Set 19 unlock quests and Prismatic Quests, with exact source/review metadata and no current-balance claim. It is immediately usable locally. The unchanged real-vector fixture covers 20 notes; the current manifest has 21. A reviewed hash-bound extension tests the new note lexically without inventing its vector. Live fixture capture requires a complete index.
6. Restrict the actual Coach native terminal schema to the turn's eligible exercise choices. An empty catalog removes the optional property entirely; validation still rejects incompatible model output. A follow-up after owner-reported reference failures also restricts evidence/passage choices after each tool batch, excludes empty retrieval and records the actual per-step context/schema hashes and serialized character size. Independent reference validation remains active; no automatic model retry is added. See [the follow-up verification](../verification/coach-references-and-cooldown.md).

## Limits and alternatives

Lexical matching can miss paraphrases or retrieve incidental word overlap. Neither score measures correctness. An incomplete eligible semantic index deliberately falls back across the whole eligible corpus rather than silently dropping new documents. This may reduce semantic recall until explicit indexing. Stemming, synonym expansion, hybrid ranking and another search service are unnecessary for this 21-note corpus and remain unevaluated alternatives.

No migration, dependency, new endpoint, public inference, quota increase or reset. Real PostgreSQL/pgvector and broad answer-quality evaluation remain separate gates. See [verification](../verification/retrieval-resilience.md) and [learning](../learning/16-retrieval-resilience.md).
