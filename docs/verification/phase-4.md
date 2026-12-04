# Phase 4 verification — scoped knowledge and RAG

Date: 2026-11-27, America/Sao_Paulo. Windows, Python 3.14.6, Node 24.18.0. New local dependencies: pgvector 0.4.2 and NumPy 2.5.5 (supports Python >=3.12). Dependency lock refreshed. No global tooling, paid service, billing setup, public deployment, commit or remote push.

## Executed checks

| Check | Actual result |
| --- | --- |
| Full API suite | **140 passed, 2 skipped**; skips are live PostgreSQL repository and pgvector retrieval tests |
| Ruff lint/format and strict mypy | Passed; 44 application source files |
| Frontend ESLint / TypeScript / route generation | Passed |
| Prettier and dependency consistency | Format check passed; `pip check` found no broken requirements |
| Production build | Passed, including `/knowledge` and prior routes |
| Offline Coach replay | **10/10 passed**, no provider calls |
| Offline recorded-real-vector retrieval | **8/8 passed**, actual ranking/filter service, no external calls |
| Live Gemini embeddings | Indexed **5 documents / 5 chunks**, model gemini-embedding-001, 768 dimensions; initial index measured 863 ms; token usage was not supplied |
| Live retrieval cases | **8/8 passed**: five targeted lookups and three incompatible-scope exclusions |
| Live demo Coach RAG | Successful `search_knowledge` then terminal response, one validated source; only fictional demo context and owned/public notes |
| HTTP smoke | Passed on existing ports 3000/8000: pages/assets, CORS, persistence, metrics, saved diagnostic/chat and knowledge state |
| Frontend Zod on actual results | Knowledge catalog and saved RAG conversation parsed successfully; one cited source ID resolved |
| Browser availability | Supported runtime returned no browser; visual/responsive/keyboard interaction QA remains pending |
| Secret exposure scan | Both configured backend keys absent from 179 versionable/browser-asset files scanned; secret values were not printed |

Core tests cover batch wire contract, key in header only, no hidden retry, failure sanitization, invalid vectors, atomic indexing, no-key reading, incremental index/cache, persistent quota/cooldown, model/dimension/hash isolation, exact set/patch/category scope and current-turn citation validation. A hostile retrieved passage cannot expand the backend tool allowlist in a controlled model replay. This is not a comprehensive real-model injection-resistance claim.

## Real retrieval evidence

The owned corpus has four methodology notes and a short attributed historical official Riot patch summary. No complete third-party page was ingested. Scope exclusions prevented the Set 13 / 14.24 patch note from being retrieved for Set 14, patch 14.23 or missing patch. Methodology notes remain generic and do not claim current-meta coverage.

The five positive topic cases retrieved the expected note in the top three. They cover final-board limits, small samples, period comparison, dominant-trait grouping and historical patch context. The three negative cases are eligibility checks, not broad out-of-domain rejection tests. Eight successful cases on five documents are a regression baseline, not general recall/precision or answer-quality proof. Cosine threshold 0.55 is not calibrated confidence.

Repeating the live check reused the index and all five applicable query embeddings. Repeating the demo Coach send returned the same saved turn with original usage. No new model/embedding calls occurred on these repeats; empty incompatible-scope cases made no embedding request.

Real document/query vectors were captured only from these owned/public texts and fixed questions into `retrieval-vectors-v1.json`, with provenance, model, dimensions and document hashes. The offline command checks hashes and replays vectors through current chunking/indexing/ranking/filter code. It never pretends to regenerate embeddings locally or consume new tokens. Explicit live recapture is available after reviewed corpus changes.

## Real source-backed Coach answer

The fixed demo question asked how to review the final board without inventing round-by-round decisions. The model requested `search_knowledge`, then cited the retrieved authored final-board note by ID. The backend attached its exact title, URL, text and hash. Manual review found the answer consistent with that passage: it distinguishes final observations from unavailable round data and proposes comparing visible placement, final level and traits. This is one spot-check, not a general semantic guarantee.

| Generation step | Returned model | Input tokens | Output tokens | Total tokens | Measured latency |
| --- | --- | --- | --- | --- | --- |
| 1 | gemini-3.5-flash-lite | 1712 | 27 | 1739 | 1414 ms |
| 2 | gemini-3.5-flash-lite | 2999 | 302 | 3301 | 1334 ms |

Thinking tokens were not supplied. The first step's elapsed time includes local validation/tool work. Embedding calls have separate execution records and budgets; missing embedding token usage remains null. The owner's generation budget remains 100, as configured by the owner before this phase; no further increase/reset was performed. Live validation sent no personal Riot history.

## Unverified gates

Docker/psql are unavailable locally. PostgreSQL DDL compiles and migration/test/CI configuration use pgvector, but the actual PostgreSQL cosine query/extension setup has not executed here. SQLite exact search was tested with real embeddings. Remote CI has not run because no push occurred. Browser visual/interaction QA remains unavailable. Current-meta knowledge coverage and broad semantic/injection evaluation are not implemented by this small corpus.
