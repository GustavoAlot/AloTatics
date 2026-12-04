# Engineering review — 2026-12-04

Historical read-only review. Subsequent corrections and current verification are recorded in [reliability hardening](../verification/hardening.md); the findings below describe the reviewed state before those changes.

## Verdict and scope

The design is appropriate for continued private, single-process MVP development. It is not yet sufficient for a public live service handling real users and inference. The implemented production mode deliberately serves only a read-only fictional demonstration; that restriction is a sound boundary, not a missing authentication shortcut to remove.

This review examined schema/migrations, repositories, synchronization/normalization/statistics, diagnostic/Coach orchestration, RAG, local/public guards, logging, frontend state, scripts and CI. The live SQLite database was inspected **read-only**. Failure reproductions used isolated in-memory databases and a simulated provider. No Riot, Gemini generation or embedding calls were made for this review. No application behavior or real records were changed.

There is no Git HEAD or tracked source baseline in the inspected repository, so findings refer to the working files, not an immutable revision. This is not a penetration test, a compliance certification or a claim that every failure path was inspected.

Priority P2 below means a material correctness/operability gap to fix in the next hardening work. It does not mean current stored data was found corrupt.

## Findings, in recommended correction order

### F1 — P2: SQLite does not enforce the declared foreign keys

Evidence: [database.py](../../apps/api/app/repositories/database.py#L111). The models/migrations declare foreign keys, but the SQLite connection factory does not enable them. An engine created through the actual application factory returned `PRAGMA foreign_keys = 0`. In a migrated isolated database, inserting an execution pointing to a nonexistent player succeeded.

Impact: application validation and current valid writes mask the missing database guarantee. A repository bug, manual maintenance or future deletion can create orphan rows. PostgreSQL would enforce the declarations, so the two supported backends differ in an important invariant.

Correction: enable foreign keys on **every SQLite connection**, including pooled/reopened connections, while following the driver's transaction requirements. Add negative insertion/deletion tests and recheck existing data before enabling enforcement. Do not repair data by deleting rows automatically.

Acceptance: invalid parent references fail, valid repository roundtrips still pass, all connections report enforcement enabled and existing `foreign_key_check` remains clean. See the [SQLAlchemy connection guidance](https://docs.sqlalchemy.org/en/21/dialects/sqlite.html#foreign-key-support) and [SQLite documentation](https://www.sqlite.org/foreignkeys.html#fk_enable).

### F2 — P2: Successful execution and report publication commit separately

Evidence: [diagnosis.py](../../apps/api/app/services/diagnosis.py#L203) marks the execution successful and calls `complete`, then later calls `save` for the report. These repository methods use separate transactions: [analyses.py](../../apps/api/app/repositories/analyses.py#L108).

Reproduction: a simulated valid model response followed by an injected report-write failure left `execution_status=success` and no saved report. Since cache reuse depends on a report, another request can consume another inference even though the first valid response was already produced.

Correction: commit the validated report and final execution/publication state atomically. Keep the earlier conservative reservation and real usage, including failures. If model success and publication success are intentionally separate concepts, model them explicitly instead of representing both with an ambiguous success state.

Acceptance: inject failure during publication; there must be no successful-publication state without its report, previous valid reports must survive and usage/reservations must not be refunded or silently regenerated.

### F3 — P2: Cancelled diagnoses can remain running after recovery

Evidence: [diagnosis.py](../../apps/api/app/services/diagnosis.py#L183) handles timeout, AppError and Exception, but cancellation is not caught there. Startup invokes only conversation recovery: [main.py](../../apps/api/app/main.py#L95), [conversations.py](../../apps/api/app/repositories/conversations.py#L12).

Reproduction: cancel a diagnostic while the simulated provider is awaiting; its execution remains `running`. Calling the same recovery routine used at startup leaves it `running`. A hard interruption after reservation has the same unreconciled state risk. This was an isolated reproduction; the inspected live database had no running executions.

Correction: record cancellation as interrupted while preserving the reservation, and reconcile unfinished standalone diagnostic executions at startup. Recovery must respect the documented single-instance assumption and must never replay a model request automatically.

Acceptance: cancellation and restart scenarios converge to an accurate terminal state, retain real usage when available, keep previous reports, and make no extra provider call.

### F4 — P2: Data lineage supports inspection, but not complete reconstruction

Evidence: [context.py](../../apps/api/app/ai/context.py#L119) includes selected match IDs in a cache fingerprint, but only the fingerprint and report/evidence are persisted. [DiagnosisReport](../../apps/api/app/schemas/diagnosis.py#L87) has filters, aggregate evidence and execution metadata, without a local manifest of the exact input snapshots. [MatchRow](../../apps/api/app/repositories/database.py#L29) has normalized data but no per-import normalizer version, acquisition timestamp or snapshot hash.

Impact: it is possible to inspect what metrics the model received and what it returned. It is not always possible to prove which exact historical snapshots produced an older report after incremental imports, particularly with automatic set selection and moving previous-period windows. A one-way cache hash is not an input manifest. Existing rows are mutable and there is no tamper-evident audit ledger.

Correction: persist a local input manifest linking both comparison windows to selected-participant snapshot hashes, normalization version and generation/prompt/schema/build identity. Keep private match/profile identifiers local; do not add them to Gemini context, public fixtures or logs. Preserve the privacy-conscious selected-participant design rather than storing entire lobbies unnecessarily.

Acceptance: reconstruct an older report's metrics after new matches are imported, from its original manifest. Distinguish this reproducibility from deterministic model output or proof that the model's interpretation is true. Cryptographic tamper evidence is a separate requirement, not something ordinary hashes alone establish.

### F5 — P2: HTTP logging has no configured durable retention or execution correlation

Evidence: [main.py](../../apps/api/app/main.py#L53) configures standard stream logging. Request events include generated request ID, method, status and duration, but no event timestamp, route template, error code or persisted execution ID. The Gemini status/type-only messages are helpful and privacy-conscious, but cannot be directly joined to a request/execution. No durable log sink/rotation/retention or backup/restore procedure is configured in the inspected project.

Impact: inference metadata is saved in SQL, but that is different from retaining HTTP/operational logs. Terminal loss or a process failure can remove the context needed to explain an incident. An external collector could provide retention, but none was verified in this review.

Correction: keep redaction, add UTC timestamps and request/execution correlation, and configure a bounded durable destination appropriate to the environment. Structured stdout is valid when a collector actually retains it. Never log keys, raw prompts/questions, provider bodies, identity-bearing URLs or private reasoning. Define and exercise a database backup/restore procedure separately from log retention.

Acceptance: trace a simulated failed request to its execution after restart without exposing private contents; demonstrate retention/rotation and restore a backup into an isolated database.

### F6 — P2: There is no source revision to audit or roll back

Evidence: `git ls-files` returned zero tracked files; `git rev-parse --verify HEAD` found no revision. Source and lockfiles exist in the working directory, but have not been committed to this local repository.

Impact: declared prompt versions and dependency locks are useful, but there is no repository history proving which source/configuration produced an execution, no review diff baseline and no Git rollback. This also weakens F4's build identity.

Correction: review ignored/private exclusions and create a local source baseline with the actual locks, migrations and tests. Future changes should be reviewable commits; attach an immutable build revision to execution provenance. Remote push/publication remains a separate owner decision.

## Database structure and actual stored data

There are ten application tables, plus Alembic's version table. Relational ownership and composite primary keys are sensible; using typed JSON snapshots for flexible final boards/reports is a reasonable MVP tradeoff. JSON is not inherently a design defect. It makes application validation, schema evolution and lineage especially important.

| Tables | Responsibility | Rows inspected |
| --- | --- | --- |
| `players`, `player_matches` | Source-separated profiles and selected-participant match snapshots | 6 profiles, 130 snapshots |
| `ai_executions`, `ai_analyses` | Reserved attempts, actual usage/status/model metadata and saved diagnoses | 36 executions, 4 reports |
| `coach_conversations`, `coach_turns` | Fixed-scope conversations and UUID-idempotent sends with actual tool traces | 7 conversations, 14 turns |
| `knowledge_chunks` | Model/dimension/hash-scoped knowledge vectors | 5 chunks |
| `embedding_executions`, `query_embeddings` | Embedding usage/cooldowns and hashed-query vector cache | 7 executions, 6 cache entries |
| `evaluation_runs` | Actually executed evaluation summaries | 1 run |

Match counts are selected-participant records, not a claim of 130 different full lobbies. The database snapshot contained one demo profile and five Riot profiles; no identities or conversation text were exported into this report.

Read-only results:

- Alembic revision `0005`; comparison of the live schema to SQLAlchemy metadata found **zero schema differences**.
- SQLite integrity check: **ok**; foreign-key check found **zero current violations**. This does not remove F1: valid current data does not prove constraints are enforced.
- Persisted match/report/execution/conversation/turn/embedding/evaluation payloads passed their application schemas. Checked SQL projections and execution references showed no mismatches.
- Execution states: 29 successful and 7 failed generation records; 8 successful and 6 failed turns; 7 successful embedding executions. Failures are retained, not erased to improve statistics.
- **36** queue/sample-size metric comparisons against independent SQL aggregations found **zero discrepancies** on stored data. Checks covered both standard queues and limits 10/20/50 with the applicable latest set. This is not a validation of every upstream Riot fact or a load benchmark.

Actual declared relationships:

```mermaid
erDiagram
    players ||--o{ player_matches : owns
    players ||--o{ ai_executions : reserves
    players ||--o{ ai_analyses : receives
    players ||--o{ coach_conversations : owns
    coach_conversations ||--o{ coach_turns : contains
```

Report-to-execution and turn-to-execution references currently live in validated JSON, not dedicated SQL foreign-key columns. Knowledge documents are a curated source manifest, not a document ownership table.

## What is well supported

- Clear Next.js/FastAPI boundary with Zod/Pydantic validation; deterministic statistics stay out of the LLM.
- Source-separated real/demo data, selected-participant normalization, fixed authorized Riot hosts, pacing, bounded retries, timeout/cooldown and atomic complete-batch match imports.
- Composite player/match uniqueness and conversation/request UUIDs; cached/idempotent reads do not invent new model usage.
- Explicit AI generation, conservative persisted budgets, disabled SDK retries, previous valid reports and actual nullable token/latency metadata.
- Server-owned Coach scope, bounded tool/context/model-call loops, allowlisted tools, transient model signatures and validation of retrieved source references.
- RAG filters model/dimensions/hash/set/patch before retrieval; offline replay modes are clearly separated from semantic-quality claims.
- Private route guards and a production candidate that rejects provider credentials/private activity. The existing gates must remain until real authentication/authorization is implemented.
- Locked dependency files, lint/format/type checks and meaningful mocked integration cases are present, even though the local Git baseline is missing.

## Verification and remaining gates

Executed in this review:

- API pytest: **152 passed, 2 skipped**; PostgreSQL/pgvector had no configured live server.
- Ruff lint/format and strict mypy: passed, 51 application source files.
- Web ESLint, TypeScript, production build and Prettier: passed.
- Offline evaluations: **10/10** Coach replays, **8/8** recorded-vector retrieval, **12/12** controlled guardrail cases. Actual output: ignored `.artifacts/engineering-review-evals.json`; not written to the personal database.
- Isolated negative probes confirmed F1–F3. These were not added as regression tests or fixed during this review; they define required tests for follow-up changes.

Not verified or not yet provided:

- Live PostgreSQL behavior/pgvector, external CI execution, load/failure testing across workers and a verified backup restoration.
- Committed frontend behavioral/E2E tests; current frontend gates do not execute dropdown/chat interactions in a browser. Previous browser QA was unavailable; this architecture review did not claim visual QA.
- Broad real-model coaching accuracy, calibrated confidence, large-corpus retrieval quality or generalized prompt-injection resistance. Valid schema/known evidence IDs do not prove factual conclusions.
- Tamper-resistant auditing, authenticated user/tenant isolation and distributed consumption limits. The current in-process locks and read-then-insert budgets deliberately assume one API instance; do not scale workers unchanged.
- Security penetration testing, a dependency-advisory audit, hosted CORS/TLS behavior and publication/policy approval.

Recommended sequence: fix F1–F3 with negative regression tests, add lineage/logging and a source baseline, then address restore/frontend/PostgreSQL gates. Reassess public live operation as a separate scoped security/product milestone.
