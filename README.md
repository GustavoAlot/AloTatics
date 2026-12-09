# AloTactics

**AI-Powered TFT Coaching Platform** · _Play smarter. Climb higher._

**English** | [Português (Brasil)](README.pt-BR.md)

AloTactics is a software and AI engineering portfolio project for learning from Teamfight Tactics match history. It combines deterministic statistics, a conversational coach and retrieval-augmented generation (RAG) to explain observed results and game concepts. Its purpose is educational post-game analysis, not assistance during a match.

> **About the public demo:** the website is a read-only demonstration using a reviewed historical snapshot. It displays saved matches, precomputed statistics and selected previously generated answers. It does **not** query new Riot profiles, update the current meta or generate new Gemini responses for visitors. The full interactive workflows are implemented in the private local application.

[Open the portfolio demo](https://alo-tatics-bay.vercel.app) · [Public API health](https://alotactics-portfolio-api.onrender.com/health/ready) · [Architecture](docs/architecture/overview.md) · [Learning notes in Portuguese](docs/learning)

The interface is in Brazilian Portuguese. Code and primary technical documentation are in English; practical learning notes are in Portuguese.

## Purpose and scope

I created AloTactics out of a passion for TFT and statistics, and a desire to connect both with my software and AI engineering studies. The motivation is to turn questions about compositions, items and player performance into an opportunity to learn how data pipelines, statistical analysis and language models work together in a usable application.

The project explores how to build an inspectable AI application around actual data: obtain and normalize observations, calculate statistics in code, retrieve relevant knowledge, constrain model access and retain execution records. It also provides concrete architecture and implementation examples for engineering interviews.

It is an independent portfolio demonstration, not an official Riot product, a replacement for large statistical platforms or a validated competitive coaching service. It does not automate gameplay, modify the client or provide dynamic in-game recommendations.

## What visitors can use

| Area                  | Public portfolio                                                                 | Private local application                                                  |
| --------------------- | -------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Overview and history  | Published profile, saved metrics, filters and match details                      | Fictional demos and authorized Riot profile synchronization                |
| Statistical reference | Precomputed champion, item, build, trait and approximate composition-core groups | Explicit bounded high-elo collection and reference rebuilds                |
| Coach                 | Two selected recorded conversations                                              | New profile-scoped conversations with bounded tools, history and RAG       |
| Insights              | Last valid recorded report, with its original date and scope                     | Explicit Gemini diagnostic generation and saved reports                    |
| Operations            | Read-only public endpoints                                                       | Private execution records, evaluation scripts, indexing, audit and backups |

### Published data

The portfolio snapshot prepared on **December 9, 2026** contains:

- **556 Set 19 reference matches** from a bounded Brazilian high-elo-seeded collection, representing **4,448 final boards**.
- **69 saved matches** from the selected real profile, **FOUR vakio#br1**. These are separate from the reference sample; normal set/queue filters still apply.
- **Two conversation excerpts with seven saved model answers**. Failed, insufficient and recovery turns were omitted from the public excerpts; private originals remain intact. These are selected examples, not a representative quality benchmark.
- The last valid Insight, originally generated on **December 5, 2026**, for **30 matches**. It was not regenerated for publication.

The attempted collection and diagnostic refresh for this release did not succeed. Existing valid data and the report were retained without changing their dates. Recorded conversations can refer to a different historical reference than the published statistical snapshot. See the [export and verification record](docs/verification/portfolio-preview-20261209.md).

### Riot API access and larger datasets

Development used Riot development/personal access, without a production key approved for public live integration. Request limits, key validity and permitted use constrain collection; development keys expire every 24 hours. The saved sample also reflects the eligible seeds, history window, pagination and application budgets. These factors explain the bounded dataset rather than coverage of the entire server. See [Riot's key and rate-limit documentation](https://developer.riotgames.com/docs/portal).

The pipeline already supports additional compatible matches through paginated collection, deduplication, durable jobs, a separate worker and materialized statistics. Broader approved access could expand that sample after capacity configuration and validation. This is preparation for growth, **not a claim that ingestion of every server match is production-ready**: sampling, throughput, storage and concurrency still need measurements at the intended scale. More access also cannot create round-by-round fields absent from the source API. See the [implemented processing boundaries](docs/decisions/0017-durable-reference-processing.md).

### Gemini free tier and response quality

The project was developed using Gemini's **free tier**, with a configurable model chosen for a cost-free prototype rather than a claim to use the strongest available model. Free access has model availability and request/token quotas that depend on the model and project; see Google's [pricing](https://ai.google.dev/gemini-api/docs/pricing) and [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits).

Free-tier access is not itself a model-quality ranking. Answer quality also depends on the selected model, evidence coverage, prompts, retrieval and validation; a paid tier alone does not fix weak context or reasoning. Provider quota exhaustion and temporary service failures are distinct from the application's local budgets. The public demo generates no new responses: it displays examples previously saved during development.

## Limitations and responsible interpretation

- **Historical, selected sample.** The reference is a finite collection seeded from eligible high-LP BR accounts, not every game on the server. The rank of every other lobby participant is not established. Findings describe this sample, not necessarily the current or global meta.
- **Unknown patch stays unknown.** Set/queue boundaries are preserved; the current reference has no reliable numeric patch identification. The application does not guess one or silently combine incompatible modes for Top 4 comparisons.
- **Final boards are incomplete observations.** They cannot establish round-by-round economy, rerolls, positioning, transitions or the decision that caused a loss. A favorable item/build association does not prove causation or a universally best-in-slot choice.
- **Composition and role inference is approximate.** Dominant traits, equipped units and composition cores are heuristics, not a complete named-archetype classifier. Static cost/asset metadata has versioned coverage and explicit missing-data behavior.
- **AI can be wrong or superficial.** Schema, citation and numeric checks reduce specific failure modes; they do not establish that every strategic statement is correct. RAG supplies context at inference time: it does not train or fine-tune Gemini, browse the web automatically or keep the meta up to date.
- **Examples are not an evaluation score.** Offline replays test orchestration, retrieval and guardrails. Broad real-model coaching quality, causal inference and regional-scale performance have not been established.
- **Public and private capabilities differ.** The public app accepts no new Coach questions or profile imports. Anonymous live inference requires a separate access, privacy, abuse-control and approved-provider design; changing a flag is insufficient.
- **Hosting has availability limits.** Render Free can sleep after 15 idle minutes and take about a minute to wake. The frontend has bounded readiness checks and manual retry; uninterrupted availability is not promised. See [Render's current limits](https://render.com/docs/free).

The public artifact contains only selected display data and anonymized aggregates. It excludes the private development database, unrelated conversations, raw reference lobbies, seed identities, provider keys and execution traces. Normal hosting access logs are separate from application conversation storage.

## How the system was designed

### Modular monolith in a monorepo

Frontend and API are independent processes with a typed HTTP/JSON boundary. Each feature owns its routes, services, contracts and persistence. Shared foundations remain independent of features; executable architecture rules check dependency direction and cycles.

```mermaid
flowchart LR
    Web[Next.js / React / TypeScript] -->|HTTP + validated JSON| API[FastAPI / Pydantic]
    API --> Features[Feature services]
    Features --> DB[(SQLAlchemy / Alembic)]
    Features --> Providers[Private Riot / Gemini adapters]
    Features --> RAG[Scoped knowledge retrieval]
    RAG --> DB
    Worker[Explicit reference worker] --> DB
```

This diagram describes the full local application. The public portfolio uses a separate read-only application factory: it constructs no Riot/Gemini clients and registers no private write routes.

| Responsibility                                               | Implementation                                                                                                           |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| Player views and runtime response validation                 | Next.js App Router, React, TypeScript, Tailwind CSS and Zod                                                              |
| HTTP contracts, orchestration and external validation        | FastAPI, Pydantic and typed provider protocols                                                                           |
| Matches, conversations, reports, jobs and execution metadata | SQLAlchemy/Alembic; SQLite locally, PostgreSQL support with psycopg                                                      |
| Statistics                                                   | Deterministic Python/SQL aggregation and published reference groups                                                      |
| Generation                                                   | Official Google Gen AI SDK, versioned prompts and bounded native function calling                                        |
| Retrieval                                                    | Curated text, embeddings, metadata filters, SQLite cosine search or PostgreSQL pgvector, with a bounded lexical fallback |
| Public delivery                                              | Vercel frontend, one Render API and a checksum-pinned GitHub Release snapshot                                            |

The implementation uses a small number of services and no agent framework. PostgreSQL/pgvector integration is configured and tested conditionally; a live local PostgreSQL run has not been verified in this workspace. The current public deployment reads SQLite, not a hosted PostgreSQL database.

### Data and statistics

Private collection requests eligible BR ladder seeds and bounded recent match histories through the official Riot API. Games are deduplicated, scope is preserved, and reference lobbies exclude opponent identities. Explicit jobs calculate aggregates and publish a complete snapshot atomically; failures keep the previous valid reference available.

The backend calculates placement distributions, average placement, Top 4/win rates, unit/item/build frequencies, approximate composition groups, supported comparisons and period trends. Sample requirements and filters belong to code. Chat reads saved results rather than collecting matches or rebuilding statistics for every question. An optional separate worker handles queued reference work; it does not initiate new collection simply because it is running.

### Coach, prompts and RAG

The private Coach combines three kinds of evidence: the selected player's saved matches, published reference statistics, and compatible curated TFT explanations. Its flow is:

1. Bind the conversation to one player/filter scope and assemble bounded recent history.
2. Let Gemini request only named, validated read-only tools, within call/time/context budgets.
3. Resolve names and calculate/select statistics in Python/SQL. Retrieve compatible knowledge by set, patch, category and embedding compatibility.
4. Return compact tool results and retrieved passages as untrusted context to the model.
5. Validate the structured answer, source references and declared numeric facts. Python renders referenced statistics; failures retain their actual status rather than being silently presented as model success.
6. Persist the conversation and actual execution metadata: model, prompt version, tool/retrieval records, supplied token counts, latency and validation outcome. Private model reasoning is not stored.

Insights uses a separate structured diagnostic workflow over a scoped evidence catalog. Both workflows share persistent generation accounting, cooldowns and last-valid-result preservation. Retrieval/indexing has its own controls; external provider availability and quota are separate from local limits.

Start a code review at [Coach orchestration](apps/api/app/modules/coach/service.py), [Coach prompt](apps/api/app/modules/coach/prompt.py), [diagnostic prompt](apps/api/app/modules/diagnostics/prompt.py), [knowledge retrieval](apps/api/app/modules/knowledge/service.py), [statistical queries](apps/api/app/modules/meta/queries.py) and the [public factory](apps/api/app/modules/demo/portfolio_app.py).

### Storage, reliability and publication

Private mode retains normalized observations, provenance hashes, conversations, reports and actual execution records. It uses foreign keys, versioned migrations, atomic publication, conservative quota reservations, correlated rotating logs and explicit backup/audit scripts. Hashes support change detection and reproducibility; they are not tamper-proof storage or proof of correct model advice. Private mode supports one API process per database plus the optional reference worker, not an unbounded distributed deployment.

The public snapshot is a three-file archive: `portfolio.json`, aggregate-only `reference.sqlite` and `manifest.json`. The Render build verifies the archive SHA-256, inner hashes, file/table allowlists and contracts before installation. Startup reads immutable files; visitors cannot modify the snapshot. Updates require a newly reviewed export/release/deploy. This avoids relying on runtime writes to a free host's ephemeral filesystem.

## Repository map

```text
apps/web/src/app/             Routes and layout composition
apps/web/src/features/        Player views, analytics, Coach, diagnostics and portfolio
apps/web/src/shared/          HTTP transport, shared contracts and UI foundations
apps/api/app/modules/         Feature services, schemas, models and repositories
apps/api/app/core/            Configuration, errors, logging and runtime primitives
apps/api/app/infrastructure/  Database and shared provider adapters
apps/api/migrations/          Alembic versions
apps/api/tests/               API, architecture, persistence and integration checks
apps/web/tests/               Frontend contracts and behavior checks
scripts/                     Launchers, collection, evaluation, audit, backup and deploy
docs/                        Decisions, learning material and verification
```

See the [code ownership guide](docs/architecture/code-organization.md) before changing module boundaries.

## Run locally without keys

Use **Node.js 24.x (24.15.0+)**, **npm 10+** and **Python 3.12–3.14**. Docker, a GPU and provider keys are unnecessary for fictional demo profiles. The source checkout does not include the private database or recorded real-data artifact.

From the repository root, in PowerShell:

```powershell
npm.cmd ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e './apps/api[dev]'
```

Start the API and web in separate terminals:

```powershell
python scripts/dev_api.py
```

```powershell
npm.cmd run dev
```

Open [localhost:3000](http://localhost:3000); local API documentation is at [localhost:8000/docs](http://localhost:8000/docs). Choose a clearly labeled fictional profile. No model calls occur without explicit private configuration. Stop each foreground process with Ctrl+C.

On macOS/Linux, use `python3`, `.venv/bin/python` and `npm` instead of the Windows variants. Development startup applies migrations automatically; private local data stays under ignored `.artifacts/`. Retain the existing `.env` if one is already configured.

### Optional private integrations and recorded preview

The root [`.env.example`](.env.example) documents separate Riot, generation and embedding switches. Copy it to an ignored `.env` only if that file does not already exist, configure keys locally and restart the API. Never put secrets in chat, Git or `NEXT_PUBLIC_*`; the public API URL is intentionally public. Personal/development Riot credentials remain private, and the portfolio deployment receives no provider keys.

For explicit indexing, reference worker operation, limits, backups and audit, use the [operations guide](docs/deployment/operations.md). For the recorded production preview, use the [portfolio guide](docs/deployment/portfolio-preview.md); it requires a separately installed reviewed artifact. For Vercel/Render configuration and the final CORS/HTTP check, use the [deployment runbook](docs/deployment/vercel-render.md).

## Verification and evaluation

Credential-free checks from the repository root:

```powershell
npm.cmd run check
npm.cmd test
npm.cmd run format:check
.\.venv\Scripts\python.exe -m pytest apps/api
.\.venv\Scripts\python.exe -m ruff check apps/api scripts
.\.venv\Scripts\python.exe -m ruff format --check apps/api scripts
.\.venv\Scripts\python.exe -m mypy --config-file apps/api/pyproject.toml apps/api/app
.\.venv\Scripts\python.exe scripts/evaluate_all.py
```

Tests cover contracts, deterministic calculations, scope isolation, persistence, provider simulations, tools, retrieval, failure paths and public/private boundaries. Core tests need no real keys. Optional PostgreSQL tests require an isolated `TEST_DATABASE_URL`; live generation and embedding checks are separate explicit operations.

The last full local deployment-preparation regression recorded **474 API tests passed, three optional PostgreSQL skips and 70 web tests passed**, with lint/types/format/build checks passing. [GitHub Actions](https://github.com/GustavoAlot/AloTatics/actions) runs web checks and Python 3.12/3.14 API jobs; see the [dated verification record](docs/verification/free-deployment-preparation-20261209.md) for actual results and deployment checks. These results are not a semantic-quality score. Manual visual/mobile/keyboard QA and broad real-model evaluation remain separate work.

## Documentation and future work

| Topic                              | Read next                                                                                                                                                                                  |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Architecture and decisions         | [Overview](docs/architecture/overview.md), [ownership](docs/architecture/code-organization.md), [ADRs](docs/decisions)                                                                     |
| Statistical methodology and worker | [Contextual statistics](docs/decisions/0016-contextual-reference-statistics.md), [durable processing](docs/decisions/0017-durable-reference-processing.md)                                 |
| Knowledge sources and curation     | [Corpus notes](docs/knowledge/curation.md)                                                                                                                                                 |
| Public artifact and hosting        | [Snapshot decision](docs/decisions/0019-read-only-portfolio-snapshot.md), [delivery decision](docs/decisions/0020-free-portfolio-delivery.md), [runbook](docs/deployment/vercel-render.md) |
| Learning and interviews            | [Portuguese learning material](docs/learning), [interview preparation](docs/learning/14-interview-preparation.md)                                                                          |
| Scope and next milestones          | [Roadmap](ROADMAP.md), [tasks](TASKS.md), [original brief](docs/product-brief.pt-BR.md)                                                                                                    |

Priorities include reviewed composition classification, stronger semantic evaluation, broader measured data/metadata coverage and operational validation. Public live AI, approved broader Riot access and regional-scale collection are separate future milestones, not capabilities promised by this demo.

## Riot notice

AloTactics is an independent project, not affiliated with or endorsed by Riot Games. Teamfight Tactics, champions, items and related assets belong to their respective owners. Demo availability does not imply Riot approval or a production API license. Riot's [TFT policies](https://developer.riotgames.com/docs/tft) require registration for player-facing products even without official API use; this repository does not claim that external registration/approval has been completed.
