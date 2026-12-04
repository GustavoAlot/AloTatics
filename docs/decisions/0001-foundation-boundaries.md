# ADR 0001 — Independent apps and a credential-free foundation

- Date: 2026-11-26
- Status: Accepted for Phase 0

## Context

The owner is an experienced full-stack developer building practical AI engineering skills. The initial environment contains Node 24, Python 3.14 and Git, but no Docker or uv. The first milestone must remain runnable and explainable without consuming external API quotas or creating unused architecture.

## Decision

1. Use the requested Next.js App Router/React/TypeScript/Tailwind web app and a FastAPI/Pydantic backend in an npm workspace monorepo. npm was already installed; there is no reason to add a second JavaScript package manager.
2. Use a project-local Python virtual environment and pip. `pyproject.toml` declares supported ranges; `requirements.lock` pins the actual resolved runtime/test tools. The lock is a pip-compatible dependency snapshot, not a hash-verified, multi-platform uv lock.
3. Delay PostgreSQL, SQLAlchemy, Alembic and Compose until Phase 1 introduces actual persistence. Delay pgvector until Phase 4. This preserves the intended stack while keeping Phase 0 independent of unavailable Docker.
4. Implement one typed liveness endpoint and a frontend runtime validator. Do not install an API code generator for one small contract. Revisit generation when the API grows.
5. Show truthful empty states rather than match fixtures before the provider/normalization milestone. Planned nav destinations are disabled and phase-labeled, not broken links.
6. Keep root backend configuration separate from public web configuration. Generate request IDs internally; log only safe metadata; use a finite browser timeout and explicit CORS.
7. Use current stable dependency versions with locks. The installed Starlette TestClient prefers HTTPX2; use it as a dev dependency instead of keeping its deprecated HTTPX fallback. This does not choose the future Riot transport prematurely.
8. Use small components and CSS without shadcn, charting or query libraries until an implemented interaction needs them. These remain valid options in the proposed stack.

## Consequences

- The initial system needs no credentials, database, GPU, containers or paid services.
- No AI capability is claimed: learning documents distinguish existing foundations from future LLM work.
- Web/API contracts must stay synchronized manually for now; invalid remote payloads are rejected by the client.
- Local Windows/Python 3.14 checks provide direct evidence; Ubuntu/Python 3.12 compatibility is a CI target pending a permitted remote run.
- The user can later compare this direct architecture with an orchestrated agent/RAG system using concrete evidence instead of framework labels.

## Alternatives considered

- A Next.js-only backend: simpler deployment but reduces Python/AI backend practice and diverges from the requested independent apps.
- Immediate PostgreSQL/Compose and full entity scaffolding: no current data flow uses them and Docker is not installed.
- Immediate LangGraph/LangChain: adds orchestration before direct model calls, tool contracts or execution state exist.
- Mandatory uv installation: useful once available, but standard venv/pip already supports the immediate milestone.
