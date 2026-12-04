# ADR 0007 — Atomic publication, private lineage and a single API owner

- Date: 2026-12-04
- Status: Accepted; local verification complete, external release pending
- Context: [engineering review](../reviews/2026-12-04-engineering-review.md), findings F1–F6

## Problem

Valid current data and passing happy-path tests did not guarantee database invariants. SQLite accepted orphan rows, diagnostics published execution success and reports separately, and a cancelled diagnosis could stay running. Existing reports did not identify exact historical inputs. Logs lacked retained correlation and restoration had not been exercised. The repository also lacked a local version baseline.

The owner wants a professional application with anonymous profile lookup and analysis, without login or signup. This milestone improves the existing system; it does not authorize publication or expose personal development keys publicly.

## Decisions

1. Enable SQLite foreign keys and a bounded busy timeout on every pooled connection. Keep PostgreSQL's native constraints. Migration `0006` links each report to its execution with a unique foreign key and backfills that link from existing report JSON. Unknown historical acquisition/lineage values remain null.
2. Reserve usage before generation. Validate output before publishing. Commit the report and final successful execution together in one transaction. On publication failure, record a safe failure while retaining measured usage, the reservation and the previous valid report. Never retry generation to repair a database write failure.
3. Settle reservation/publication operations under cancellation. Mark interrupted provider work failed. At startup, reconcile unfinished generation, embedding and conversation records without replaying calls or refunding quota.
4. Enforce one API process per database with an OS-held SQLite file lock or a PostgreSQL advisory lock. Acquire ownership before migration/recovery; release it after provider shutdown. Do not remove lock files to bypass ownership. In-memory tests are exempt. This deliberately avoids claiming distributed coordination from in-process locks.
5. Persist private input manifests: exact recent/previous selected-participant snapshot references and canonical hashes, interpretation version, code/lock digest and hashes of context, instruction and schema. Record acquisition time/version/hash for new imports. Model context and public report contracts do not receive the manifest. Coach uses one dashboard snapshot per turn and the same manifest across its model steps; private reasoning/signatures remain transient.
6. Provide a read-only audit CLI that resolves stored references, detects snapshot changes and recalculates diagnostic metrics. It reports legacy unknowns explicitly. Hashes enable change detection, not signatures, historical reconstruction of unretained raw Riot responses, or proof of an LLM's factual correctness.
7. Emit allowlisted UTC JSON logs with server-generated request IDs, execution IDs, safe error codes and measured durations. Local logs rotate with bounded storage; hosted stdout requires a retained log collector or configured persistent file volume. Do not log prompt/chat text, player IDs, secrets, raw exceptions or private reasoning.
8. Use SQLite's online backup API and a checksum/schema/row-count manifest. Restore only to a new path, never overwrite a live database. Keep backups private and outside Git. PostgreSQL backup/restore requires its native tooling and a separate verified drill.
9. Add database failure/cancellation/recovery regressions and jsdom component tests for profile selection, keyboard behavior and display formatting. Keep browser visual/E2E, hosted and live PostgreSQL checks distinct from these passing tests.
10. Prepare both native hosting processes in the review-only blueprint and establish a secret-reviewed local Git baseline. No remote action follows automatically.

## Product boundary

No login UI is introduced. Development remains local/private; production remains the credential-free read-only fixture candidate of ADR 0006. Anonymous public live inference is a separate design/release gate: approved Riot access, audience/privacy terms, protection of private conversation/report access, coordinated consumption/abuse controls and owner approval. These requirements do not prescribe an account system and cannot be satisfied by changing a flag or exposing the current loopback routes.

## Consequences and evidence

The application now rejects duplicate DB owners rather than pretending to support multiple workers. Migrations require API shutdown, a backup and explicit execution outside development/test. Storage failure cannot be made fully recoverable while the disk remains unavailable; a running reservation is conservatively reconciled on the next successful startup. Retained quotas may overcount interrupted work, which is safer than untracked retries.

See [verification](../verification/hardening.md), [operations](../deployment/operations.md), `tests/test_hardening.py`, and `apps/web/tests`. PostgreSQL locking/migrations/pgvector and Linux CI are configured but were not run locally.
