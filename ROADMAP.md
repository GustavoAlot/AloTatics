# AloTactics roadmap

This roadmap is incremental. Phases 0–5 define a deliberately small MVP; the original 3–5 focused development days is a target, not a delivery guarantee. The portfolio demonstrates capabilities only after implementation and verification.

| Phase | Deliverable | Acceptance gate | Status |
| --- | --- | --- | --- |
| 0 — Foundation | Monorepo, initial UI, configuration, health endpoint, CI and architecture/learning docs | Run both processes locally without credentials; pass relevant lint, type checks, tests and web build | Implemented and locally verified; browser visual QA pending |
| 1 — TFT data | Official Riot client, provider protocol, demo fixtures, normalization, persistence, metrics, dashboard/history | Useful credential-free demo; mocked integration tests; private real sync documented and tested with credentials when available | Implemented; real sync of 20 matches verified. Browser QA, Docker/PostgreSQL and remote CI remain unverified |
| 2 — First LLM integration | Official Gemini SDK, versioned prompts, validated diagnostics, token/latency capture | Real structured diagnostic with a configured key; explicit unavailable state without one; mocked tests | Implemented; real demo diagnosis and cache hit verified. Browser QA remains pending; broader quality evaluation is later work |
| 3 — Coach and tools | Chat persistence, explicit tools, bounded loop and context, recorded tool executions | Questions execute actual allowlisted tools; missing evidence is acknowledged; first eval cases | Implemented; live demo tool loop/idempotency and 10 offline replays verified. Browser QA and broad semantic evaluation remain pending |
| 4 — RAG | Authorized documents, chunking, embeddings, PostgreSQL/pgvector, set/patch filters and references | Retrieval can be evaluated separately; responses cite retrieved sources; no fabricated URLs | Implemented; real embeddings, 8 retrieval cases and source-backed demo Coach verified. PostgreSQL/pgvector runtime and browser QA remain pending |
| 5 — Quality and public-demo preparation | Guardrails, execution Lab, evaluations, quotas, deployment configuration and policy review | Credential-free checks/evals; documented free-tier limits; demo prepared; publication only with owner approval | Implemented locally: Lab, 30 offline cases, session/global controls and read-only demo candidate. No publication; owner/policy, browser/hosting and optional PostgreSQL gates remain pending |
| 6 — Later evolution | Screenshot analysis, LangGraph where justified, advanced observability, read-oriented MCP, composition lab, auth and approved public Riot integration | Independent scoped milestones; none blocks the initial MVP | Backlog |

## MVP completion criteria

After Phase 5, the player-facing UI was simplified without starting Phase 6: one profile search, four user functions, display-only game-name cleanup and internal analysis metadata kept in backend/docs. Lab/settings UI routes were retired; existing source URLs remain read-only. See `docs/verification/player-ui.md`; browser interaction QA is still pending.

- Local setup works from the README and the web interface opens.
- Demo profiles, consistent match history and deterministic metrics work without Riot credentials.
- Private connected mode can retrieve real match history using a valid local key.
- A configured model can generate a validated diagnostic and answer coach questions with observable tool executions.
- RAG retrieves authorized, appropriately scoped knowledge with actual references and handles missing evidence.
- Basic AI execution metrics, tests and a small evaluation suite are available.
- Architecture and practical educational documentation explain the implemented design.
- A public demo can be prepared independently of a Riot production key, subject to registration/policies. Public hosting and live provider validation are separate gates.

## Deferred until needed

After reliability hardening, an explicit owner-requested maintenance milestone reorganized the existing implementation by feature: a modular-monolith API and feature-oriented frontend, with shared provider/execution/HTTP boundaries and executable dependency rules. No Phase 6 functionality, migration or publication was introduced. See [code organization](docs/architecture/code-organization.md), [ADR 0008](docs/decisions/0008-feature-modules.md) and [verification](docs/verification/feature-modules.md).

No payments, subscriptions, production microservices, advanced composition classifier, multi-agent orchestration or broad authentication system in the initial foundation. Free-tier provider conditions and model availability will be rechecked at the relevant phase, rather than promised now.

## Reliability hardening — 2026-12-04

This scoped follow-up addresses the engineering review without starting all of Phase 6: SQLite foreign keys, atomic diagnostic publication, interruption recovery, exact private input lineage, correlated retained local logs, exclusive database ownership, readiness, tested backup restoration, frontend behavioral regressions and a local Git baseline. See [verification](docs/verification/hardening.md) and [ADR 0007](docs/decisions/0007-reliability-and-private-audit.md).

The product target is anonymous profile lookup/analysis, without login/signup. No public live integration is enabled or published by this follow-up. Approved Riot access, privacy/audience and anonymous access/abuse controls require a separate reviewed milestone. Browser visual/E2E, actual hosted operation and optional PostgreSQL/pgvector remain release gates.
