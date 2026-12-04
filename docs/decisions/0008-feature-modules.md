# ADR 0008 — Feature modules with internal layers

- Date: 2026-12-04
- Status: Accepted and locally verified
- Supersedes: global layer folders as the primary code organization; preserves ADRs 0001–0007 runtime/data guarantees

## Context

The owner wants organization suitable for continued growth and maintenance, using Centrocone's feature-oriented monorepo as a reference. Previously, changing Coach crossed global `api`, `services`, `repositories`, `schemas`, `ai` and web `components`/`lib` directories. Execution accounting also lived in the diagnostic repository, coupling Coach to diagnostic persistence. Routers imported policy from other routers, and all ORM declarations shared one database file.

## Decision

Keep a modular monolith: independent Next.js/FastAPI processes in the existing monorepo, one versioned database and one API owner. Group backend behavior in `app/modules/<feature>` and frontend behavior in `src/features/<feature>`. Use internal layers only where implemented behavior needs them.

- `players`: profile/history snapshots, normalization, synchronization, Riot/demo ports and adapters; frontend profile state/search and match detail.
- `analytics`: deterministic filtering/metrics, dashboard contracts, input-window lineage; frontend dashboard, scope controls and filter serialization.
- `diagnostics`: diagnostic prompt/context/validation, report orchestration, report persistence and API/UI.
- `coach`: conversation persistence, bounded native function loop, tool registry, prompt, API/UI.
- `knowledge`: corpus/chunking, embedding port/adapter, vectors, indexing/retrieval, persistence, API and read-only source UI.
- `generation`: shared execution contracts, provider ports, accounting/recovery and availability. No dependency on diagnostic or Coach features.
- `activity`: private metadata/evaluations and read-only input audit. Its existing UI source remains unrouted; no technical player navigation is added.
- `demo`: recorded example and fixture-only startup policy, with the allowed profile IDs supplied by composition.

`core` owns configuration, errors, strict schemas, safe HTTP helpers, hashes, logs and runtime controls. It imports no feature. `infrastructure` owns engine/session/migration plumbing and the shared Gemini adapter; provider contracts live outside that adapter. ORM declarations move unchanged into feature `models.py`; `model_registry.py` composes the complete metadata before migrations. Cross-feature foreign keys keep their existing string table names.

`main.py` remains the explicit composition root: instantiate implementations, inject provider contracts, share one execution lock/repository, register routers and manage lifecycle. `api/access.py` owns existing shared HTTP policy. No router imports another router. Services do not import HTTP routes or concrete external providers.

Frontend feature API files use one shared validated HTTP transport. Feature contracts remain with their feature; common health/execution contracts stay in `shared`. Shared formatting and dashboard filter controls are extracted from the full dashboard view. App Router files compose feature views/providers; shared code does not depend on features or routes. Existing global CSS is colocated by feature and imported in the same order by the root layout.

## Deliberate shared boundaries

Coach still reuses the existing `DiagnosisQuery` request-filter contract, preserving stored conversations and the exact OpenAPI schema. It imports that schema, not the diagnostic service/repository. Execution accounting is independent; diagnostic publication still updates the shared execution row and report in one SQL transaction. Activity/demo policy intentionally read multiple feature tables. One database enables these small, explicit collaborations without distributed transactions.

Existing native Google SDK content types remain in generation ports and the Coach loop for protocol visibility. This is not a claim of framework-free domain purity or a full DDD implementation. No generic repository framework, event bus, new database, microservice, authentication flow, dependency or new model call is introduced.

## Verification and consequences

Architecture regressions check shared-foundation direction, service/provider separation, router independence, backend feature cycles, complete table registration and frontend runtime import cycles. ESLint prohibits shared-to-feature and feature-to-route imports. Existing failure/quota/idempotency/privacy tests remain exercised.

The pre/post OpenAPI documents compare equal: 16 paths and 49 schemas. ORM comparison reports zero drift; existing database rows were preserved. HTTP URLs, payloads, prompt versions, limits and source fixtures remain compatible. Moving source changes the source digest/cache fingerprint: reports remain saved and may be marked stale; this never triggers generation automatically. Historical provenance hashes are not rewritten.

No forwarding modules preserve old internal imports: tests, launchers and learning guides now point to feature owners. Existing verification/review records are historical; see the new [verification record](../verification/feature-modules.md) and [code map](../architecture/code-organization.md). This reorganization does not establish multi-worker scaling, PostgreSQL/hosted validation or public live inference.
