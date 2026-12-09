# Code organization and change guide

The application is a modular monolith in a monorepo. Backend and frontend use feature ownership, with internal layers for implemented responsibilities. The structure follows the organization principle inspected in Centrocone; its Java/framework/infrastructure code was not copied.

```text
apps/api/app/
  main.py                 composition, lifecycle and HTTP error handling
  model_registry.py       complete ORM metadata composition
  api/                    health, aggregate configuration and shared access policy
  core/                   feature-independent foundation
  infrastructure/         SQLAlchemy plumbing and Gemini adapter
  modules/
    players/              schemas, models, repository, service, router, ports, providers
    analytics/            schemas, deterministic service, lineage, observations/recent/study, router
    diagnostics/          schemas, models, repository, service, router, prompt/context/validation
    coach/                schemas, models, repository, service, router, prompt/tools/window
    knowledge/            schemas, models, repository, service, router, corpus/vectors/ports/provider
    generation/           schemas, models, repository, capability and provider ports
    activity/             schemas, models, repository, router, read-only audit
    meta/                 bounded cohort collection, materialized statistics, provider/ports/router
    demo/                 recorded-example schema/router and startup policy
apps/web/src/
  app/                    routing, layouts and workspace composition
  features/               players, analytics, diagnostics, coach, knowledge, activity, demo
  shared/                 HTTP transport, common contracts, formatting and shared components
```

## Where a change belongs

| Change | Backend owner | Frontend owner |
| --- | --- | --- |
| Profile lookup, new match import, provider normalization | `modules/players` | `features/players` |
| Metric or period/filter definition | `modules/analytics/service.py` | `features/analytics/contracts.ts` and views |
| Diagnostic instruction or validation | `modules/diagnostics` | `features/diagnostics` |
| Coach tool/answer/conversation behavior | `modules/coach` | `features/coach` |
| High-elo collection, aggregation and reference reads | `modules/meta` | Consumed through existing Coach/Insights; no collector screen |
| Corpus, embedding compatibility or retrieval | `modules/knowledge` | `features/knowledge` |
| Shared generation quota/reservation/recovery | `modules/generation/repository.py` | Common execution schema in `shared/contracts/generation.ts` |
| Execution/evaluation reading or private audit | `modules/activity` | Internal source only; no player route |
| Official game portraits, labels and icon resolution | Explicit key-free snapshot compiler in `scripts/build_game_asset_catalogs.py`; no API/DB layer needed | `features/game-assets` with reviewed catalogs, loader, renderer and safe fallback |
| HTTP timeout/error/session handling | Shared HTTP policy and `core` | `shared/http.ts` |
| Database engine or new migration | `infrastructure/database.py`, feature models, `migrations` | No database access from web |

Use explicit imports from the owning file. Package `__init__.py` files do not re-export the entire system. Keep provider implementations behind the existing `Protocol` contracts; reserve their construction for the application root. Add a table/port/layer only when an implemented workflow needs it.

## Dependency rules

Backend foundation imports no feature. Player and generation modules remain independent of other features. Analytics consumes player contracts. Diagnostics consumes player/analytics/generation capabilities and the knowledge retrieval port. Analytics also owns deterministic final observations and server-authored study recipes; both diagnostics and Coach consume them without depending on each other's orchestration. Coach consumes those capabilities and knowledge; it reuses the existing diagnostic filter schema for compatibility, without importing diagnostic orchestration or persistence. Activity/demo may aggregate persisted metadata. The backend feature graph must remain acyclic.

Routes handle HTTP and shared access policy; services coordinate workflows; repositories handle SQL; models declare storage; schemas validate boundaries. Typed provider ports separate orchestration from concrete Riot/Gemini adapters. Native SDK types are intentionally retained for the bounded Coach protocol; no new framework is hidden behind these ports.

Every table is registered centrally with the same `Base.metadata`. Diagnostic report publication and execution success still share one transaction across their owning modules. Keep those invariants when editing persistence. Do not create separate engines/databases per feature.

Frontend `app` composes features. Feature views use their APIs/contracts plus shared transport and other explicit reusable capabilities. `shared` cannot import features or routes. Feature code cannot import App Router composition. Runtime import cycles are tested; a UI module may use an analytics filter bar or recorded example without importing an entire dashboard component.

## Checks and limits

Run the normal API/web test and lint commands from the README. `test_architecture.py`, frontend `architecture.test.ts` and ESLint restrictions enforce the rules. Database/HTTP behavior is covered separately by integration tests and exact OpenAPI comparison during this refactor.

The organization makes ownership and changes easier to follow. It does not itself provide multiple API workers, distributed quotas, production hosting, public live inference or proof of semantic model quality. Those operational limits remain as documented in ADR 0007.


The observed-pattern milestone (ADR 0013) keeps sanitized lobby/rank capture and official unit references inside `players`; deterministic grouping and query composition belong to `analytics`; Coach and diagnostics consume these capabilities. The existing shared transaction now also saves selected-match, lobby and rank observations atomically. Its additive migration and typed routes are distinct from the earlier ownership-only refactor. No new empty feature, database, microservice or agent framework is introduced.
