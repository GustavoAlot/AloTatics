# ADR 0019 — A reviewed real-data portfolio snapshot

- Date: 2026-12-09
- Status: Implemented for local production preview; publication pending owner review

## Problem

The owner wants a usable portfolio based on retained match/reference data and one
or two real conversation examples, without a public Riot key or live inference.
The existing Phase 5 production factory intentionally rejects real/private data.
Relaxing its guards or deploying the local database would expose unrelated
profiles, conversations, execution traces and collection checkpoints.

## Decision

1. Keep the existing local application, private guards and fixture-only factory
   unchanged. Add an explicitly selected portfolio factory that loads a reviewed
   artifact and registers only bounded read routes. It creates no provider client,
   reads no dotenv and registers no generation, synchronization, Lab, knowledge
   administration or collection endpoint.
2. An explicit exporter creates a **new directory** from a selected real profile
   and one or two conversation IDs. It projects only display fields, substitutes
   public application/match identifiers and retains original game data, answer
   text and dates. Failed/running turns, insufficient answers and numeric-recovery
   answers are excluded. This is a curated excerpt, not the complete history or a
   quality evaluation. Known credential/email patterns abort export for review.
3. Project the latest valid diagnostic into display-only fields. A failed refresh
   never replaces it or changes its date. Do not fabricate provider executions,
   token counts, citations or freshness for the public examples.
4. Copy exactly one published reference and its actual materialized groups into
   a separate two-table SQLite file. Exclude raw lobbies, seed identities, source
   keys, jobs, checkpoints and private execution data. Keep every materialized
   window/view in this artifact; expose a small bounded selection through the UI.
   Queries reuse `MetaQueries`; they do not rerun collection/materialization.
5. A manifest written last contains file SHA-256 hashes and actual export counts.
   Loading verifies hashes, strict public contracts, table allowlists, snapshot
   identity/state/payload and group counts. Hashes detect accidental changes; they
   are not signatures or proof that the model's interpretation is correct.
6. Public reference connections use SQLite `mode=ro&immutable=1` after verification.
   Export reads of an active private database use `mode=ro` **without immutable**,
   so committed WAL records remain visible. Never modify the live source or reuse
   the private DB as a deployment artifact.
7. The existing typed frontend uses an additive `portfolio` capability and explicit
   published profile list. Overview/history retain deterministic filters and match
   details; a separate reference table supports saved champion/item/build/trait/core
   statistics. Coach reads selected excerpts; Insights reads its fixed recorded
   report. Neither offers generation or refresh controls.
8. A local supervisor builds a separate `.next-portfolio` output, uses ports
   3001/8001, overrides only its children's public API URL and supervises their
   lifecycle. Occupied ports are refused. `--check` exercises HTTP and exits; normal
   operation accepts Ctrl+C or `q` + Enter. Development on 3000/8000 is independent.

## Limits and release gate

Snapshots are historical, regional and selected; approximate composition keys and
final-board associations do not establish optimal decisions, current meta or
round-by-round play. Recorded conversational references can differ from the
published reference; the UI says so. Text requires owner review even when all
contracts pass. Manual browser visual QA remains separate from HTTP/component tests.

Artifacts currently live under ignored `.artifacts/portfolio/`, outside source Git
history. The actual reference file is about 269 MiB; choose an artifact/distribution
strategy during hosting review instead of committing a large database or the
private source. Riot registration/policies, target host, operating terms and owner
approval still precede publication. Public live Gemini is a separate scope and is
not enabled by this decision.
