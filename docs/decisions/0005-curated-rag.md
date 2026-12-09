# ADR 0005 — Small, scoped, inspectable RAG

- Date: 2026-11-27
- Status: Accepted for Phase 4

## Problem and behavior

The coach can inspect player statistics but needs documented study guidance and historical context. It now retrieves bounded passages from a locally curated corpus, with provenance and explicit set/patch compatibility. The backend attaches only source records actually retrieved in the current turn.

## Decisions

1. Start with five Portuguese documents: four original AloTactics methodology notes and one short attributed paraphrase of Riot's historical Set 13 patch 14.24 publication. Store title, URL, authorization basis, source kind, review date, language, category, optional set/patch and body. No scraping, arbitrary URL ingestion, current-meta coverage or third-party article copies.
2. Split at paragraph boundaries, cap chunks at 900 characters and use 100-character overlap only when splitting long paragraphs. Version this policy (`paragraph-v1`). Hash full document metadata/content and each chunk; changed sources are excluded until reindexed. The five current short documents produce five chunks.
3. Use the official Gemini SDK with environment-selected embedding model and dimensions, explicit opt-in and the existing backend key. Example `gemini-embedding-001`, 768 dimensions, was verified as text-only/free-tier eligible in official docs on this date; the application cannot verify a project's billing tier. Use `RETRIEVAL_DOCUMENT` versus `RETRIEVAL_QUERY`, validate count/dimensions/finiteness/nonzero norm and normalize vectors.
4. Represent each text as its own SDK `Content`. The installed SDK merges a list of strings into one content, so a transport test verifies one embedding request per distinct content inside one synchronous batch HTTP request. Disable hidden retries and use finite timeouts.
5. Preserve SQLite as the local default with exact cosine over normalized vectors. PostgreSQL uses pgvector's native vector column and cosine-distance ordering. Migration 0004 enables the extension only on PostgreSQL. Compose and CI use `pgvector/pgvector:pg17`. Exact search is sufficient for this corpus; no approximate index is claimed. Live PostgreSQL remains unverified locally because the tools/server are unavailable.
6. Filter by exact model, dimensions, chunk policy and document hash before similarity ranking. Generic methodology can apply across scopes. Set-specific documents require that set; patch-specific documents require **both** matching set and explicit patch. Category separates methodological guidance from patch claims. No cross-patch fallback or similarity-based override of metadata.
7. Return up to three hits by default (maximum five), with text, hash, URL, source kind, scope and cosine score. Default threshold 0.55 is a configurable heuristic, not confidence or a universal calibrated cutoff. Empty/incompatible/missing-index cases are explicit. Never fabricate references from model memory.
8. Add `search_knowledge` to the coach's allowlist. The model supplies a bounded query and category; player/conversation owns set/patch. Require source IDs from the current successful retrieval and a corresponding tool reference. Store validated `KnowledgeHit` citations server-side; the model never supplies their URLs. Keep URLs out of generated answer text as before. Retrieved text remains untrusted context, never system instructions.
9. Indexing is explicit and incremental. Embed missing chunks, validate the complete batch, then save atomically. Cache query vectors for 24 hours, keyed by exact query/model/dimensions/task policy; store only the hash and vector, cap at 256 entries. Reindexing unchanged inputs and repeated cached queries make no provider request.
10. Use a separate persisted embedding request budget (default 20 per rolling 24 hours), one embedding HTTP attempt, provider cooldown and one in-process knowledge lock. Every actual embedding batch/query reserves an attempt; failures count. Generation keeps its existing shared diagnostic/coach budget, including the owner's configured value. A coach retrieval can use an embedding request in addition to its model-generation steps. No billing or global services configured.

## Owner-supplied guide extension — 2026-12-04

The owner requested curation of supplied Markdown guides without requiring video links. Fifteen condensed summaries (`provided_summary`) extend the original five documents, with timestamp attribution and internal URLs. New `fundamentals` and `strategy` categories support player questions. Unknown patches remain unknown. After owner clarification, the economic example also applies to live Set 19: a PBE mention is source context and does not create a patch constraint. Its exceptional numbers remain qualified; true patch-specific sources keep exact filtering. New passages keep their caveats within 900 characters. No raw transcripts, automatic ingestion, migration or provider change is introduced. See [curation inventory](../knowledge/curation.md).

Coach prompt `2.1.1` distinguishes guide recommendations from personal facts, asks for concrete rationale/exceptions and avoids unsolicited personal exercises for conceptual questions. Omitted category searches all compatible categories. The real-vector regression advances to v2 with full membership/hash checks; v1 remains historical. Diagnostics/Insights do not retrieve guides in this extension. Live generation availability and semantic limitations are recorded in [verification](../verification/rag-curation.md).

## Original Phase 4 verification and boundaries

Actual Gemini embeddings indexed the corpus and passed eight scoped retrieval cases. A real demo coach turn called `search_knowledge`, then returned a source ID resolving to the authored final-board note; manual review found its guidance consistent with the passage. Repeated sends reused the same saved turn. No personal Riot history was sent by validation.

Recorded real public-corpus/query vectors allow `scripts/eval_retrieval.py` to reproduce ranking/filter checks offline, with document-hash assertions and no credentials. Eight cases (five positive topic lookups and three scope exclusions) are a small regression set, not proof of broad recall, model factuality or complete injection resistance. Credential-free SDK/workflow tests also cover invalid vectors, source IDs, scopes, failed indexing and quota/cache behavior.

Alternatives rejected for this phase: framework-managed RAG (unnecessary hidden control flow), sending the entire knowledge base on every question (no separately testable retrieval), managed vector hosting (unneeded cost/dependency), keyword-only search labeled as semantic search (misleading), and ingesting current-meta websites without permission (unjustified provenance/rights risk).

Official references: [embedding tasks/dimensions](https://aistudio.google.com/docs/embeddings), [model](https://aistudio.google.com/docs/models/gemini-embedding-001), [pricing](https://aistudio.google.com/docs/pricing#gemini-embedding), [pgvector Python](https://github.com/pgvector/pgvector-python), [pgvector](https://github.com/pgvector/pgvector).
