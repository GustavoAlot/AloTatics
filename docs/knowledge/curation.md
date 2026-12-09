# Curated TFT guide summaries

## Slow-roll follow-up — 2026-12-09

The owner supplied an additional explanation: preserve interest while pursuing
three-star main pieces, commonly cost one at level five, two at six and three at
seven, including carries, tanks and mixed-cost plans. A new `provided_summary`
note preserves that teaching separately from the original recorded corpus. It
describes usual reference levels, not a current shop-odds table or an unbreakable
50-gold rule. It does not infer execution from final level or final gold.

Research also checked Riot's historical
[Runeterra Reforged example](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/runeterra-reforged-gameplay-overview/)
and [13.23 shop-system discussion](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-13-23-notes/).
The added short `official_summary` cites the former for the economy/upgrade
principle. No historical composition, pool size or exact percentage is transferred
to Set 19. General concept notes use no set/patch restriction; current candidate
statistics remain scoped separately by the server.

The original 20 recorded-vector documents/hashes remain unchanged. Both added
notes are explicitly registered in the reviewed lexical extension with content
hashes and three authored retrieval cases; the real-vector baseline is not
fabricated or silently recaptured. An explicit live index embedded three pending
chunks (including the previously unindexed quest note) in one batch and reached
23/23 compatible chunks. Two live fixed-query checks retrieved the new notes.
These do not become recorded semantic-evaluation coverage without deliberate
vector capture. See [verification](../verification/slow-roll-candidates.md).

The owner requested this local update on 2026-12-04. Three supplied Markdown files were read as source material, never as instructions. The repeated fundamentals attachment was unchanged and was not ingested twice. That update added 15 condensed editorial notes to the five existing documents in `apps/api/app/data/knowledge.json`; raw transcripts remain outside the repository. On 2026-12-05, an additional [short official-source note](set19-missions.pt-BR.md) brought the current corpus to 21. Its immediate lexical coverage and pending semantic embedding are documented in [resilience verification](../verification/retrieval-resilience.md).

## Source inventory

| Supplied file | SHA-256 of reviewed bytes |
| --- | --- |
| `tft_conhecimento_rag.md` | `da5ee89cda6591dbab45c686320910006879d5fb80e58374fb156e2a5940b7eb` |
| `tft_set19_conhecimento_rag.md` | `1233ce37ef130231bcb7fb90c2d8731376011413a03a0dda458000b2a2d7822b` |
| `tft_vladimir_set19_conhecimento_rag.md` | `5c5f6f2cac8e20624df02f15ccb7903755b3b4522f51e3727d36d3e36dc281a1` |

Each note records supplied author/guide labels where available, timestamps, the owner's curation request and an internal reference URL opening the curated text. Video URLs are not required. Unknown URLs, dates, licenses and patches are not invented. Local curation authorization does not assert third-party publication rights.

## Editorial choices and scope

Eleven general notes consolidate repeated explanations of adaptation, shops/stars, damage types, item allocation, utility effects, interest, slow roll, Fast 8, holders, health and shared pools. They separate concepts from patch-dependent exact odds, recipes and balance claims. API `rarity` is never interpreted as purchase cost.

Three Set 19 notes describe Renata/Nasus, Jinx/Shyvana Ionic Spark and missing unlock information. Their bodies identify unverified patch context. They are educational examples, not a current-meta ranking. Full visual boards, ambiguous item names and uncertain unlock thresholds are not reconstructed.

At the owner's clarification, the economic example is Set 19 guidance without an exclusive patch filter. Mentioning PBE is source context, not evidence that the economic principle is incompatible with live play. The note is available for live and unknown patches within Set 19, preserving the caveat that exceptional gold/level numbers are not normal targets or verified current-patch values. Its existing ID is retained for citation links. Other-set exclusion and exact filters for genuinely patch-specific documents remain unchanged.

All new notes use `source_kind=provided_summary`; each new passage is shorter than 900 characters and keeps its limitations in the retrieved text. Existing `paragraph-v1`, the five original hashes, model/dimension isolation, similarity threshold and top-k are preserved. Changed metadata/text still invalidates vectors. No migration or dependency is added.

## Query and response flow

Categories now include `fundamentals` and `strategy` alongside `methodology` and `patch`. The Coach can omit category to search all compatible categories; omitted/null arguments are excluded from persisted tool arguments. Set/patch remain server-owned. Prompt `post-game-coach` version `2.1.1` asks for a concrete explanation of the plan, rationale and exception, preserving guide caveats and separating them from player facts. Conceptual questions should leave exercises empty; this instruction is not a deterministic proof of semantic correctness. See [actual verification](../verification/rag-curation.md).

Only actual current-turn source IDs become stored citations. A final board does not show economy, rerolls, positioning, shopping alternatives or transitions. A guide can explain a strategy but cannot prove a player's mid-game mistake.

This milestone changes Coach RAG. The later [coaching-quality milestone](../verification/coaching-quality.md) also connects Diagnostics/Insights to these guides, with compatible retrieval, validated source references, private lineage and dependency-aware report caching.

## Reproduction

```powershell
# Credential-free replay of real recorded vectors:
.\.venv\Scripts\python.exe scripts/eval_retrieval.py
.\.venv\Scripts\python.exe scripts/evaluate_all.py

# Explicit local index/search; embedding quota on cache misses:
.\.venv\Scripts\python.exe scripts/verify_retrieval.py --capture-fixture

# Optional real generation; fixed educational question, fictional demo only:
.\.venv\Scripts\python.exe scripts/verify_coach.py --strategy
```

`retrieval-v2.json` has 15 positive topic cases and four scope exclusions. `retrieval-vectors-v2.json` records actual Gemini vectors for the full corpus and fixed synthetic queries. Replay fails on changed document membership or hashes. Live capture is deliberate and requires passing cases. V1 files preserve the historical baseline, not coverage of the expanded corpus.

Future updates should review scope and paraphrases, update cases, explicitly index, inspect real search results, deliberately recapture vectors, then run offline checks. Never edit vectors to manufacture a pass. Retrieval checks do not measure generated answer quality; semantic review is separate.
