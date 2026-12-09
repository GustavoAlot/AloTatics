# AloTactics

**AI-Powered TFT Coaching Platform**

*Play smarter. Climb higher.*

AloTactics turns Teamfight Tactics match history into a foundation for evidence-based post-game learning. It is both a portfolio project and a practical AI engineering learning environment.

**Current milestone: a private high-elo BR statistical reference, with resumable collection and saved aggregates used by Coach/Insights.** History, match detail and overview use reviewed versioned Data Dragon images and Portuguese labels, with readable fallbacks. The local app retains private Riot data, diagnostics, Coach, RAG and reliability controls; canonical observations stay unchanged; explicit recent-window requests now receive a bounded matching AI context. See [recent-window verification](docs/verification/recent-match-window.md). A separate credential-free read-only public candidate is prepared. See [asset verification](docs/verification/game-assets.md), [code ownership](docs/architecture/code-organization.md) and [hardening](docs/verification/hardening.md). Nothing has been published; browser/hosted and owner/policy gates remain pending.

UI: Brazilian Portuguese. Code and primary technical documentation: English. Practical learning materials: Brazilian Portuguese.

## Recorded portfolio preview

For the prepared Vercel Hobby + Render Free deployment, see the
[step-by-step guide](docs/deployment/vercel-render.md). The public data is a pinned
Release asset, separate from source Git history; use the correct local Git/VS Code
account and `main`. See [actual preparation results](docs/verification/free-deployment-preparation-20261209.md).

A separate provider-free production preview now uses a reviewed frozen real-data
snapshot: the selected FOUR vakio#br1 profile, 69 saved matches, a 556-game / 4,448-board
aggregate reference, two conversation excerpts with seven saved answers, and the
last valid recorded Insight. The attempted fresh collection/key validation and
diagnostic refresh failed; original source/report dates remain visible. Source
changes are separated into local commits; actual upload and hosting status must
be checked independently in the deployment verification.

With repository dependencies installed and the locally prepared artifact present:

```powershell
.\.venv\Scripts\python.exe scripts/preview_portfolio.py
```

Open **http://localhost:3001**. This single command supervises the read-only API on
8001 and a separate production web build. Ctrl+C or `q` + Enter stops the preview;
development on 3000/8000 remains independent. `--check` runs build/HTTP checks and
exits. The local snapshot is ignored, approximately 269 MiB, and is not bundled
with a source checkout. See [preparation and review](docs/deployment/portfolio-preview.md),
[ADR 0019](docs/decisions/0019-read-only-portfolio-snapshot.md) and
[actual verification](docs/verification/portfolio-preview-20261209.md).

## What works

- Explicit private high-elo BR collection, targeting up to 1,000 unique recent games, with paginated histories, shared Riot pacing, per-attempt budgets, pause/resume and identity-free final boards. SQL reads published statistics for composition cores, units, builds, items and matched-window trends. First actual collection: **487 games / 3,896 boards**, without guessing unknown patch metadata. See [verification](docs/verification/high-elo-reference.md) and [ADR 0015](docs/decisions/0015-high-elo-reference.md).

- Landing, one shared profile search, overview, historical match list, match details, Coach and Insights. Technical settings remain in local configuration and backend APIs.
- Two explicitly fictional demo profiles with 20 and 50 prepared historical Set 13 matches. They are not current-meta recommendations.
- Private BR1 Riot lookup by Game Name + Tag Line, recent match IDs, selected-player match details and ranked snapshot when available.
- Incremental synchronization, persisted match snapshots, duplicate prevention and a short synchronization cache.
- Backend-calculated average placement, Top 4, win rate, placement distribution, period comparison, patch performance and recurring traits/units/items.
- Dominant-trait grouping with set/patch/queue boundaries; it is explicitly not a complete composition classifier.
- Filters for 10/20/50 matches, patch, set and standard TFT normal/ranked queues.
- Timeout, bounded retry/backoff/jitter, shared rate pacing, Retry-After cooldowns and safe errors for expired/refused keys, missing data and upstream failures.
- Pydantic API contracts and Zod runtime validation in the web app. Real data is never replaced with demo data on failure.
- Optional Gemini diagnostics in **Insights**: strengths, points to investigate, observations, hypotheses and recommendations. Complete reports, training plans and evidence references remain persisted; the player UI shows the summary and actionable findings.
- Versioned prompt, bounded de-identified context, Pydantic output validation, reference checks, sample-based confidence caps, persisted reports and actual usage/latency metadata.
- One model request per diagnostic generation, explicit regeneration, a local report cache and a persistent rolling 24-hour request budget. Missing keys/provider failures leave statistics and saved reports usable.
- **Treinador IA**: conversations saved per profile with fixed filters, bounded recent memory, eight read-only data/reference tools, validated references and recorded per-step usage. The player sees answers, suggested actions and a backend-calculated recap for reviewed recent windows; internal traces remain in the database/API. Every coach generation shares the diagnostics budget.
- Idempotent message submissions, preserved history on failure, startup recovery of interrupted turns, and a credential-free ten-case replay evaluation command.
- Knowledge backend: 21 curated notes, including 15 condensed owner-provided guide summaries on fundamentals, economy, items and Set 19 examples. Explicit indexing, real Gemini embeddings and source-backed Coach and Insights answers preserve set/patch/category and model/dimension/hash isolation. General economic guidance also applies to live Set 19; mentioning PBE does not create an exclusive patch filter. [Curation and limits](docs/knowledge/curation.md).
- SQLite exact cosine locally, PostgreSQL/pgvector migration and optional live integration test, plus 19 retrieval regressions using recorded real vectors without external calls.
- Internal observability API: actual generation/embedding records, rolling global/session budgets, bounded Coach tool/retrieval summaries and optionally persisted evaluation runs. Current 55 offline cases comprise 18 Coach, 25 retrieval/cache/lexical and 12 guardrail checks; old stored runs retain their historical counts. Lab/settings pages were retired from the player app.
- Read-only public candidates: the original isolated fictitious-data factory and the explicitly selected real-data portfolio snapshot factory. Both block live AI, Riot, private conversations and Lab. The portfolio exposes only reviewed projections and materialized aggregate reads; neither loads provider credentials.

A private Riot validation synchronized 20 official matches. Separately, an authorized real Gemini call produced a validated diagnostic using **20 fictional demo matches**, with a subsequent cache hit. Real Riot history was not sent during that Gemini validation. No private exports or credentials are versioned. See [Phase 2 verification](docs/verification/phase-2.md). Browser rendering/interaction QA remains unavailable; no screenshots are fabricated.

Phase 3 live validation also used only the fictional demo: actual metrics and period tools ran, a grounded answer was saved, and resubmitting the same message ID made no new model call. The final prompt revision has offline coverage; live checks exposed imperfect exercise suggestions, so a valid schema is not treated as a coaching-quality guarantee. See [Phase 3 verification](docs/verification/phase-3.md).

Phase 4 real embeddings and all eight retrieval cases passed; a real demo Coach answer retrieved and cited an authored final-board note. Its saved output passed the frontend contract. No personal match history was sent during these validations. PostgreSQL/pgvector runtime and browser interaction remain unverified locally. See [Phase 4 verification](docs/verification/phase-4.md).

Phase 5 adds actual execution visibility and release boundaries, without new live provider calls. It verifies local production-mode fixture reads and rejects private/live routes. The public example is the reviewed fixed demo RAG response from Phase 4, not fabricated or freshly generated output. See [Phase 5 verification](docs/verification/phase-5.md), [public candidate guide](docs/deployment/public-demo.md) and [ADR 0006](docs/decisions/0006-quality-and-public-candidate.md).

## Architecture

```mermaid
flowchart LR
    Browser[Next.js / React / TypeScript] -->|HTTP + Zod validation| API[FastAPI + Pydantic]
    API --> Sync[Bounded synchronization service]
    Sync --> Demo[Authored demo provider]
    Sync --> Riot[Private Riot provider\nregional account/matches\nplatform ranking]
    Sync --> DB[(SQLAlchemy / Alembic\nSQLite local or PostgreSQL)]
    DB --> Metrics[Deterministic Python metrics]
    Metrics --> API
    Metrics --> Context[Bounded anonymous evidence catalog]
    Context --> Gemini[Official Google Gen AI SDK\nversioned system instruction / JSON schema]
    Gemini --> Validate[Pydantic + reference checks]
    Validate --> Reports[(Saved reports + execution metadata)]
    Reports --> API
    API --> Coach[Bounded coach loop / recent memory]
    Coach --> Tools[Allowlisted Python tools / fixed player scope]
    Tools --> Metrics
    Coach --> Gemini
    Coach --> Chats[(Conversations / turns / actual tool results)]
    Chats --> API
    Coach --> Retrieve[Scoped knowledge retrieval]
    Docs[Owned notes / short attributed historical summary] --> Embeddings[Explicit Gemini embeddings]
    Embeddings --> Vectors[(SQLite exact cosine / PostgreSQL pgvector)]
    Retrieve --> Vectors
    Vectors --> Sources[Retrieved passages / validated source IDs]
    Sources --> Coach
```

The apps remain independent processes in one monorepo. SQLite is the local default; PostgreSQL/pgvector is the target hosted storage with versioned migrations. Model/embedding SDK calls are isolated in adapters. No agent framework is needed for these bounded workflows.

```text
apps/web/src/
  app/                 Routing and layout composition
  features/            Player, analytics, diagnostics, Coach, knowledge and demo UI/API/contracts
  shared/              Validated HTTP transport, common contracts, formatting and shared UI
apps/api/app/
  main.py              Explicit composition and resource lifecycle
  model_registry.py    All feature ORM metadata, same database
  api/                 Health, aggregate configuration and shared HTTP policy
  core/                Feature-independent configuration/errors/logging/runtime primitives
  infrastructure/      Engine/sessions/migrations and shared Gemini adapter
  modules/             Players, analytics, diagnostics, Coach, knowledge, generation, activity, demo
apps/api/migrations/   Alembic schema versions
apps/api/tests/        Credential-free unit/integration tests
data/fixtures/         Authored fictional scenarios
docs/                  Architecture, decisions, learning and verification
scripts/               Local launcher, migrations, HTTP smoke and explicit live check
```

See [architecture](docs/architecture/overview.md), [ADR 0002](docs/decisions/0002-tft-data.md), [roadmap](ROADMAP.md), [tasks](TASKS.md) and the [original brief](docs/product-brief.pt-BR.md).

## Local setup

Requirements: Node.js `^22.22.2 || ^24.15.0` with npm 10+, Python 3.12–3.14. Locally verified on Windows, Node 24.18.0 and Python 3.14.6. Docker, a GPU, paid services and API keys are not required for demo mode.

From the repository root, in PowerShell:

```powershell
npm.cmd ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e './apps/api[dev]'
```

Dependencies are already installed in the current development workspace. Start two terminals:

```powershell
python scripts/dev_api.py
```

```powershell
npm.cmd run dev
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000), [API health](http://localhost:8000/health) or [interactive OpenAPI](http://localhost:8000/docs). `Ctrl+C` stops a manually started process. `npm.cmd` avoids PowerShell policy issues; virtualenv activation is unnecessary.

On macOS/Linux use `python3 -m venv .venv`, `.venv/bin/python` for pip/check commands, `python3 scripts/dev_api.py` and `npm run dev`. That OS matrix is configured in CI but has not run remotely.

Development/test startup automatically applies Alembic migrations. Local data is stored in ignored `.artifacts/alotactics.db`. Production startup does not run migrations automatically; use the explicit command below with an appropriate database configuration.

Run one API instance. Stop it with Ctrl+C in its original terminal before restarting, especially after `.env` changes. An old reloader/worker can remain alive after its parent is terminated and keep serving port 8000. Inspect `Get-NetTCPConnection -State Listen -LocalPort 8000` and confirm the project process tree before ending any process. For Gemini transport failures, backend logs record bounded exception types/OS/TLS codes; provider HTTP failures log only their status. Raw errors, credentials and request contents are excluded. Riot and Gemini use separate keys; renewing the daily Riot key does not renew Gemini access.

## Using demo and real profiles

1. Open **Visão geral**. A clearly labeled demo profile loads without a Riot request.
2. Use the single search field at the top of the app. Its dropdown includes the demo profiles and saved searches. Select a profile with a click or the arrow keys and Enter; Escape closes the dropdown.
3. For a new real lookup, enter the full **Nome#Tag** and click **Buscar**. Brazil is the supported region. Live lookups still require the private Riot configuration below; choosing a saved profile reads local history.
4. Select a sample size, patch, set or queue. Filters operate on saved data; use the refresh icon beside the active profile to import up to the selected 10/20/50 recent match IDs. A larger display limit alone does not fetch more data.
5. Open **Histórico de partidas** and **Ver partida** for final-board observations.
6. Open **Insights**, select the intended filters and click **Gerar diagnóstico**. Generation remains explicit. Saved reports keep their original sample/date and show a stale notice when needed. Evidence, execution JSON, tokens and study plans are not shown in the player app.
7. Open **Treinador IA**, choose filters and click **Nova conversa**, then submit a question. Existing conversations retain their filters; new turns query currently saved data within that scope. Reading saved conversations never calls the model.
8. Development configuration, indexing and execution inspection belong to this README, the API and repository scripts. Inspect `GET /api/lab` locally for recorded executions/budgets/evaluations; use local OpenAPI for knowledge index/search operations. Indexing and uncached searches consume embedding quota. These actions are not linked from the player app.

History, match detail and overview now display official Data Dragon portraits/icons and Portuguese labels from reviewed versioned catalogs. Final-board portraits retain actual stars; trait/item rows keep names and quantities. Missing assets fall back to readable text, and compact portraits expose names on hover/focus. Only presentation is enriched: stored IDs, metrics, evidence and model output remain canonical. See [asset verification](docs/verification/game-assets.md) and the [earlier UI refresh](docs/verification/player-ui.md).

The sync endpoint requests recent IDs across queues. Filtering can therefore show fewer ranked games than the requested import count. Standard ranked (1100) and normal (1090) are analyzed separately; other modes are saved when valid but excluded from these comparisons. The default set is the most recently played set in the selected queue.

## Riot key setup

The ignored root `.env` is backend-only. Copy `.env.example` if it does not exist, then edit it locally:

```dotenv
ENABLE_RIOT_INTEGRATION=true
RIOT_API_KEY=your-local-key
```

Never put a real key in this README, a versioned example, conversation or `NEXT_PUBLIC_*` variable. Restart the API after changing/renewing the key; editing `.env` does not automatically reload settings. The web client never receives the key.

Development/personal keys are used only for private local development. Connected operations also check the client address, Host and (for sync) Origin. Production configuration rejects enabled Riot integration. This is not a substitute for authentication in a future public product.

To run an explicit live check without exposing the key:

```powershell
.\.venv\Scripts\python.exe scripts/verify_riot.py --game-name YourName --tag-line YourTag --limit 20
```

This is a real API call and can consume quota; it is never part of core CI. Renew a temporary key by replacing its local value and restarting. Key rejection is reported explicitly; saved matches remain readable while the enabled private environment is available.

## Environment variables

Backend values come from root `.env` or process environment. Public web configuration comes from `apps/web/.env.local`; defaults work without copying it.

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_ENV` | `development` | `development`, `test`, `production` |
| `APP_NAME` | `AloTactics` | API service identity |
| `DATA_PROVIDER` | `demo` | Default query source; individual requests explicitly identify their provider |
| `ENABLE_RIOT_INTEGRATION` | `false` | Enable private local Riot operations; prohibited in production |
| `RIOT_API_KEY` | empty | Backend secret; no key required for demo |
| `RIOT_DEFAULT_PLATFORM` | `BR1` | Currently supported platform |
| `DATABASE_URL` | empty | Default SQLite file, or `postgresql+psycopg://...`; secret, never returned by the API |
| `CORS_ORIGINS` | localhost/127.0.0.1 port 3000 | JSON array of exact HTTP(S) origins without paths |
| `MAX_MATCHES_PER_SYNC` | `50` | Import cap, between 10 and 50 |
| `RIOT_REQUEST_INTERVAL_SECONDS` | `1.3` | Conservative spacing across outgoing requests |
| `RIOT_TIMEOUT_SECONDS` | `8` | Timeout per upstream request |
| `RIOT_MAX_RETRIES` | `2` | Additional attempts for transient failures; authentication/404/429 are not blindly retried |
| `SYNC_CACHE_SECONDS` | `60` | Cache window for an equal/smaller requested history window |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Public web API address; set only in web configuration |

### Gemini setup and privacy

Use a key from an appropriate [Google AI Studio project](https://aistudio.google.com/api-keys), then configure only the ignored backend `.env`:

```dotenv
AI_PROVIDER=gemini
ENABLE_AI_GENERATION=true
GEMINI_API_KEY=your-local-key
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite
```

Restart the API and reload the browser to pick up changed availability. `GEMINI_CHAT_MODEL` has no hardcoded Python default; the example was checked as free-tier eligible on 2026-11-27 in the official [pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) and [model documentation](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite). Availability/limits depend on the project and can change. The app cannot infer a project's billing tier from its key; no paid project, billing account or automatic charge setup is performed.

The unpaid service may use submitted content and outputs for product improvement under Google's [terms](https://aistudio.google.com/docs/terms#unpaid-services). Automatic diagnostic/tool context excludes names, Riot IDs, PUUIDs, profile/match IDs, timestamps and rank. Generating from a real profile still sends performance data to Google. **Coach questions and selected prior conversation text are sent as written**, so avoid personal information in free text. All conversation reads/writes are local-only, including demo conversations. Reviewing saved reports/conversations makes no new model request.

| Backend variable | Default | Purpose |
| --- | --- | --- |
| `AI_PROVIDER` | `gemini` | Implemented provider |
| `ENABLE_AI_GENERATION` | `false` | Explicit opt-in; generation routes remain local-only in this phase |
| `GEMINI_API_KEY` | empty | Backend-only secret |
| `GEMINI_CHAT_MODEL` | empty in code | Select an available model via environment |
| `AI_TIMEOUT_SECONDS` | `60` | Model-call timeout, 5–120 seconds |
| `AI_MAX_OUTPUT_TOKENS` | `8192` | Provider output-token cap |
| `AI_MAX_CONTEXT_CHARS` | `16000` | Bound evidence text + system instruction + serialized response schema; not a token estimate |
| `AI_MAX_CALLS_PER_24H` | `10` | Persisted global reservation limit in a rolling 24-hour window |
| `AI_SESSION_MAX_CALLS_PER_24H` | `20` | Persistent per-anonymous-browser-session generation reservations; also subject to global limit |
| `MAX_REQUEST_BODY_BYTES` | `32768` | Mutating request-body cap, before schema parsing; body reception has a 10-second deadline |
| `AI_MIN_INTERVAL_SECONDS` | `15` | Interval between interactions; internal coach continuations skip only this interval |
| `AI_CACHE_SECONDS` | `86400` | Reuse an identical player/context/prompt/schema/model report |

The SDK's automatic retries are disabled. Invalid JSON, unknown references, URLs, blocked/truncated output, quota errors and timeouts do not publish partial diagnoses. Failed attempts count conservatively toward the local call budget. **Gerar novamente** bypasses report reuse but still respects the budget/cooldown. Cache invalidation includes the prompt body/version, output schema, selected matches, context and model.

For private local testing, both generation reservation limits accept values from
1 to 1,000. A looser local setup is `AI_MAX_CALLS_PER_24H=1000` and
`AI_SESSION_MAX_CALLS_PER_24H=500` in the root `.env`; reload the API after changing
them. Code/examples retain the conservative defaults above. These are application
guardrails, separate from Google's quotas. Raising them preserves existing
reservations and does not reset the rolling 24-hour window.

An anonymous browser UUID (`X-Session-ID`) is hashed for the separate session cap. It is not a login and can be reset; global controls remain in effect. Older reservations still count globally but are not retroactively assigned to a browser session. Non-browser clients without the header use a shared local fallback session. Every model step, including internal continuations, counts toward both caps; only the inter-interaction interval is skipped internally.

An explicit live check uses only an owned demo profile and may consume quota on a cache miss:

```powershell
.\.venv\Scripts\python.exe scripts/verify_diagnosis.py --profile demo-luna
```

This command is separate from credential-free CI and does not analyze real player history. Tokens are recorded only when supplied by Gemini; latency is measured locally. Financial cost is not estimated or presented as a charge. A cache hit retains the original generation's recorded usage rather than implying a new inference occurred.

### Coach limits and verification

The coach has no live web/meta lookup. Match tools read a single authorized dashboard snapshot; `search_knowledge` retrieves only compatible curated passages. Tools cannot change player/filter scope or execute SQL, commands or arbitrary URLs. A terminal `finish_coaching` call carries the strict answer schema. Native terminal declarations offer only actual current-turn reference choices, exclude empty retrieval and distinguish tool IDs from passage IDs. Each step records its actual context/schema hash. The chat retains failed questions and shows the saved cooldown deadline without automatically resending. Tool/source references must resolve to current successful results; source URLs are attached by the backend. This validates structure/reference existence, not complete factual accuracy. Exercises may still need human review.

| Backend variable | Default | Purpose |
| --- | --- | --- |
| `COACH_MAX_MODEL_CALLS` | `3` | Model steps per question; each reserves one shared daily call |
| `COACH_MAX_TOOL_CALLS` | `4` | Data queries per question |
| `COACH_MAX_OUTPUT_TOKENS` | `2048` | Output-token cap per model step |
| `COACH_MAX_CONTEXT_CHARS` | `24000` | Serialized instruction, declarations and content cap per step |
| `COACH_MAX_HISTORY_TURNS` | `4` | Maximum prior successful question/answer pairs; oldest omitted first |
| `COACH_MAX_TURNS` | `30` | Saved sends per conversation; at most 50 conversations per profile |
| `COACH_TIMEOUT_SECONDS` | `120` | Whole-turn timeout |
| `COACH_TOOL_TIMEOUT_SECONDS` | `3` | Tool wait timeout; tools perform only bounded local reads |

For a larger local context budget, set `COACH_MAX_CONTEXT_CHARS=48000` in the root
`.env` and reload the API. This is the supported upper bound; the default remains
24,000. It limits serialized characters across instructions, tool declarations,
history and query results per model step. Call quotas and output-token limits are
configured separately. An environment-file change requires an API reload/restart.

```powershell
# Offline: isolated in-memory demo DB, no external calls or real credentials.
.\.venv\Scripts\python.exe scripts/eval_coach.py
# Live: API must be running; fixed fictional demo question only.
.\.venv\Scripts\python.exe scripts/verify_coach.py
```

The live script saves a demo conversation/request ID in ignored `.artifacts/coach-demo-check.json`; repeats reuse that ID. `--new-attempt` explicitly requests another generation and consumes quota. A timeout in the UI preserves the request ID for **Verificar envio**; it never silently starts a new inference. Model-call failures still count conservatively. When the default 10-call rolling budget is exhausted, saved reports/conversations remain readable. The limit is local configuration, independent of Google's provider quota.

Coach API: `GET/POST /api/players/{player_id}/conversations`, `GET .../{conversation_id}`, and `POST .../{conversation_id}/messages` with `{request_id: UUID, message: string}`. Request IDs are scoped to a conversation; a different message with the same ID is a conflict. Failed turns remain visible and do not enter subsequent memory. All generations share one local lock; run one API worker.

### Knowledge/RAG setup

The same ignored backend key is used for embeddings; no new service account or billing setup is required by the code. Model/free-tier terms were checked against [official documentation](https://aistudio.google.com/docs/models/gemini-embedding-001) and [pricing](https://aistudio.google.com/docs/pricing#gemini-embedding) on 2026-11-27. The app cannot infer a project's actual billing tier. Corpus text and search queries go to Google under the project's terms; player identity/history is not included in indexing.

```dotenv
ENABLE_KNOWLEDGE_EMBEDDINGS=true
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSIONS=768
EMBEDDING_MAX_CALLS_PER_24H=20
KNOWLEDGE_MIN_SIMILARITY=0.55
```

Restart the API after `.env` changes. The example embedding model has no Python default. Indexing/search are explicit; application startup never calls Google. All indexing/search writes remain local-only. The local 20-call embedding budget is separate from `AI_MAX_CALLS_PER_24H`: a coach turn can consume both types. Batches and failures reserve calls, with no hidden retry. Metadata records measured latency and only supplied tokens. A repeated index with identical documents/model/dimensions or a cached equivalent query makes no new embedding request.

The source manifest is `apps/api/app/data/knowledge.json`: original texts/condensed summaries, attribution, authorization basis, review date, language, category, source kind and optional set/patch. No remote fetch/scrape occurs during ingestion. Chunks respect paragraphs, cap at 900 characters and overlap only for long paragraphs. Metadata/content hashes invalidate stale vectors; changed model/dimension requires reindexing. Missing keys leave notes and saved citations readable. Categories are `methodology`, `fundamentals`, `strategy` and `patch`; omitted category searches all compatible notes. Supplied guides are not verified current-meta evidence. Insights also retrieve compatible notes through one bounded server-owned query per uncached analysis. They retain match-data-only operation when retrieval is unavailable; see [coaching quality](docs/verification/coaching-quality.md).

Generic methodology applies across scopes; patch-specific material requires both exact set and explicit patch. Search filters compatible sources before ranking and returns at most three hits by default (maximum five). The configurable cosine threshold is a heuristic, not calibrated confidence. When eligible indexing is incomplete, embeddings are disabled/busy/unavailable, quota blocks a new vector, or semantic retrieval has no hits, a bounded local word-matching fallback searches the same scope-compatible reviewed texts. It explicitly reports lexical provenance and a separate score with `similarity=null`; it does not claim semantic similarity. The current base does not cover live patches, complete strategy guides or current meta.

```powershell
# Offline: actual recorded public vectors + current ranking/filter implementation.
.\.venv\Scripts\python.exe scripts/eval_retrieval.py
# Live, fixed owned/public queries only; cache misses consume embedding quota.
.\.venv\Scripts\python.exe scripts/verify_retrieval.py
# Live five-game review, fixed fictional demo only; repeated ID is reused.
.\.venv\Scripts\python.exe scripts/verify_coach.py --recent
# Live Coach RAG check, fixed demo question only; repeated ID is reused.
.\.venv\Scripts\python.exe scripts/verify_coach.py --knowledge
```

The v2 recorded fixture contains real vectors for original editorial notes/summaries and fixed synthetic queries, with model/dimensions/provenance/document hashes. Recapture deliberately after a reviewed corpus change with `scripts/verify_retrieval.py --capture-fixture`, inspect the diff and rerun offline evals. Do not change expected results to hide regressions. The resilience runner keeps those 19 cases, adds one equivalent-query cache case, and separately tests five current-corpus lexical cases. The unchanged semantic fixture covers 20 notes; the additional official Set 19 note has a hash-bound lexical extension and awaits explicit semantic indexing. A complete index is required before fixture capture. These checks establish retrieval and scope, not general answer quality. [Actual curation verification](docs/verification/rag-curation.md) distinguishes successful indexing/search from generation failures and semantic limitations.

Knowledge API: `GET /api/knowledge`, `POST /api/knowledge/index`, `POST /api/knowledge/search` with `{query, category, set_number, patch, top_k}`. UI and Coach show the actual retrieved text/source, not fabricated citations. Embedding query cache stores hashes and vectors for 24 hours, capped at 256 entries; it does not persist free-text queries. Cache equivalence normalizes NFC, whitespace and case, preserving accents, punctuation, numbers and word order. Exact legacy keys can be reused with their original expiry. Diagnostic queries prioritize observed unit item records, stars and board presence rather than input-list order. See [retrieval resilience](docs/verification/retrieval-resilience.md) and the [official-source note](docs/knowledge/set19-missions.pt-BR.md).

### Internal Lab, offline evaluation and public candidate

`GET /api/lab` is guarded as a local-only internal read. It supports bounded `limit`, `offset`, `kind` and `status` filters. Its aggregate turn traces omit free-text questions, tool arguments/results and identity; individual private conversations remain available through their existing guarded routes. The Lab reports supplied tokens and measured timing, without invented cost or private reasoning.

```powershell
# No real credentials/provider calls; save actual suite outcomes to the local Lab.
.\.venv\Scripts\python.exe scripts/evaluate_all.py --save --output .artifacts/quality-latest.json
# Separate public-mode API candidate, NEW fixture DB, no root dotenv or provider keys.
.\.venv\Scripts\python.exe scripts/serve_public_demo.py --database .artifacts/public-review.db --port 8001 --origin http://127.0.0.1:3001
# Another terminal, while the candidate runs:
.\.venv\Scripts\python.exe scripts/check_public_demo.py
# Source allowlist + SHA-256 manifest for owner review; never deploys or pushes.
.\.venv\Scripts\python.exe scripts/package_demo.py --output .artifacts/public-demo-candidate.zip
```

Production requires an explicit isolated fixture database and rejects provider credentials/live flags. Its API checks private-activity tables before serving; it never copies the private development database. The public fixture lookup is read-only. Live AI/embeddings, conversations, Riot reads and internal Lab remain blocked by the backend independently of hidden navigation. The Coach example is clearly labeled recorded. The source archive excludes secrets, private DBs, `.git`, logs, dependencies and build output.

The app module now exports a factory without import-time settings reads. The local launcher uses `app.main:create_app --factory`; the old `app.main:app` path is a factory alias, not a pre-created instance. Use the supplied launchers to keep local/public configuration explicit.

`render.yaml` and the [hosting/policy guide](docs/deployment/public-demo.md) are preparation only. No account, billing, portal submission, remote push or deployment occurred. Public live AI and public real-account integration are not enabled by this candidate. The release still requires owner approval, Riot registration/policy resolution, browser QA and hosted checks; optional live PostgreSQL is a separate unverified gate.

Sync has a 180-second operation timeout. If a Riot cooldown would be long, the server returns Retry-After instead of holding a request open; later calls respect the shared cooldown. In-memory pacing/locks are designed for one local API worker, not a public multi-worker deployment.

### Optional PostgreSQL

Docker Compose provides PostgreSQL with pgvector (`pgvector/pgvector:pg17`); apps still run from the terminals above. Migration 0004 enables the extension on PostgreSQL. No approximate vector index is needed for this tiny corpus. Docker was unavailable locally, so Compose and a live PostgreSQL/pgvector session have not been verified here; SQLite search was exercised with real vectors.

Set a local `POSTGRES_PASSWORD` for Compose and a matching `DATABASE_URL=postgresql+psycopg://...` in the ignored `.env`, then:

```powershell
docker compose up -d postgres
.\.venv\Scripts\python.exe scripts/migrate_db.py
```

The Compose port binds to loopback. Use a separate test database for `TEST_DATABASE_URL`; do not point the integration test at a production database. CI defines an ephemeral PostgreSQL service, without a real credential.

## Verification

```powershell
npm.cmd run check
npm.cmd test
npm.cmd run format:check
.\.venv\Scripts\python.exe -m pytest apps/api
.\.venv\Scripts\python.exe -m ruff check apps/api scripts
.\.venv\Scripts\python.exe -m ruff format --check apps/api scripts
.\.venv\Scripts\python.exe -m mypy --config-file apps/api/pyproject.toml apps/api/app
.\.venv\Scripts\python.exe -m pip check
```

With both servers running:

```powershell
python scripts/smoke.py
```

The smoke check loads a demo profile, so it writes fictional records but never calls Riot or Gemini. It verifies pages/assets, CORS, persistence, metrics, detail routes and saved diagnostic/chat state. It does not execute browser JavaScript or replace responsive/keyboard/visual testing.

Conversational milestone results (2026-12-07): **291 API tests passed, 2 PostgreSQL skips**, **52 frontend tests passed**, and **56/56 offline evaluation cases** passed. Strict mypy (91 app files), Ruff lint/format, ESLint, TypeScript, Prettier and production build passed. Actual fictional-demo Coach checks completed under the existing model and budgets; explicit review still identifies jargon, unnecessary retrieval and methodological overstatement. These are bounded examples, not a semantic benchmark or a controlled comparison of models. See [conversational verification](docs/verification/conversational-coach.md). Earlier Riot acquisition, backup/preservation, provider-error and context-budget checks remain documented milestones. Core tests/evals require no real credentials. Browser visual/E2E, actual PostgreSQL and hosted operation remain separate gates.

GitHub Actions defines web checks and API jobs on Python 3.12/3.14 with PostgreSQL. No push or remote workflow execution has been performed. `package-lock.json` and the pip-compatible `requirements.lock` pin resolved dependencies; the Python file is a snapshot without hashes, not a universal multi-platform lock.

The subsequent [controlled Gemini investigation](docs/verification/gemini-controlled-checks.md) passed **306 API tests** (two optional PostgreSQL skips), **56 offline cases**, Ruff lint/format and strict mypy (93 app files). No frontend code changed in that follow-up. Thirteen real owned-text/demo checks included both successes and HTTP 503; the final normal diagnosis still failed. No permanent provider fix is claimed. The explicitly authorized temporary session cap was restored from 30 to its original default 20, preserving all reservations and global cap 100.

The high-elo reference milestone passed **320 API tests** (two optional PostgreSQL skips), **55 frontend tests**, **56 offline cases**, lint/format/types and the web build. Actual acquisition saved **487 ranked Set 19 lobbies / 3,896 boards** from eight available high-tier seeds. Aggregation took **1,070 ms** and five direct-loopback reference queries took **12.51–23.47 ms** for that sample. All observed patches remain unknown; verified current-patch/cost claims and real-model strategic quality are not established. See [actual verification](docs/verification/high-elo-reference.md).

## Code ownership

Player views use a larger shared type scale, clearer card/filter hierarchy and concise Portuguese titles. Missing numeric patch information is omitted from presentation rather than displaying raw client-version placeholders; raw observations and query scope remain unchanged. See [readability verification](docs/verification/readability.md).

Features own their routes, services, schemas and persistence; only implemented layers exist. Provider contracts isolate orchestration from adapters. Shared generation accounting is independent of diagnostic reports; table ownership does not change the existing atomic report/execution transaction. The frontend groups feature API calls, Zod schemas, views and styles, with thin App Router composition and a common HTTP transport.

Architecture tests enforce dependency direction, backend feature cycles, frontend runtime cycles, route independence and complete table registration; ESLint keeps shared code independent. See [ADR 0008](docs/decisions/0008-feature-modules.md) and the [change guide](docs/architecture/code-organization.md). That ownership refactor preserved the existing contract; subsequent milestones add explicit typed routes and optional backward-compatible fields.

## Reliability and operation

SQLite enforces foreign keys on every connection. A validated diagnosis and its final successful execution commit together; failed/cancelled work retains conservative quota accounting and the previous valid report. Startup reconciles unfinished reservations without repeating model calls. An OS/advisory lease enforces one API owner per database; multiple workers are unsupported.

New imports record acquisition metadata. New diagnostic/Coach executions pin private input references and hashes; `scripts/verify_audit.py` verifies them without provider requests. Legacy provenance stays explicitly unknown. These hashes detect changes and support reproducibility; they do not certify model advice or provide tamper-proof storage.

Development retains correlated UTC JSON logs in ignored `.artifacts/logs/api.jsonl` with bounded rotation. `scripts/backup_db.py` creates/verifies SQLite backups and restores only to a new path. Hosted stdout needs explicit log retention; private data needs persistent storage and independently retained backups. Follow the [operation and recovery runbook](docs/deployment/operations.md) for commands, readiness, migrations, audit and restoration.

The product remains without login/signup. The current public candidate serves fixtures and a labeled recorded answer. Anonymous live lookup/analysis needs a separately reviewed policy, privacy, consumption/access-control and approved-key design; exposing the current private routes is not a deployment shortcut.

## Learning and next steps

Read [LLM fundamentals](docs/learning/01-llm-fundamentals.md), [prompt engineering](docs/learning/02-prompt-engineering.md), [structured outputs](docs/learning/03-structured-outputs.md), [data foundations](docs/learning/00b-tft-data.md) and [interview preparation](docs/learning/14-interview-preparation.md).

Phase 2 uses the official SDK directly so model inputs, outputs and failure behavior remain inspectable. Phase 3 adds a bounded tool-calling coach; Phase 4 adds RAG with authorized documents, embeddings, pgvector, scope filters and actual retrieved-source references. Planned agent flow: **question → bounded context/tools → argument validation → execution → evidence assessment → grounded answer → execution metadata**. Planned RAG flow: **authorized source → chunks/metadata → embeddings → filtered retrieval → source-backed generation**.

The tests verify schema, references, SDK behavior and failure handling. The implemented offline runner covers 55 orchestration, retrieval and guardrail cases; it is not a broad benchmark of coaching quality or factual correctness. Bounded tool calling, scoped RAG and internal observability APIs are implemented; broad semantic quality evaluation remains future work.

## Limits and publication

- Final-board data cannot establish round-by-round spending, rerolls, positioning or causal explanations for a loss.
- Composition groups are dominant traits, not complete archetypes. Small samples, different patches and unequal period sizes must be interpreted cautiously.
- Unit/item/trait identifiers are preserved. Official portraits/icons and Portuguese static labels cover reviewed releases of sets 13, 15, 16, 18 and 19, with readable fallbacks elsewhere. This catalog does not supply current-meta recommendations or infer unavailable item IDs.
- Current ranking is an optional synchronization snapshot, not a reconstructed historical rank.
- A valid JSON schema and genuine reference IDs do not prove every natural-language claim. Confidence is capped with a sample-size heuristic, not a calibrated probability. Review the actual evidence; no claim of complete hallucination prevention is made.
- Browser visual/interaction QA, actual PostgreSQL/Docker execution and remote CI remain unverified.
- No hosting, paid services, billing, remote repository, push or external registration has been configured.

Riot [TFT policy](https://developer.riotgames.com/docs/tft) requires registration for player-facing products even without official API usage; demo mode does not waive it. Before public release, recheck registration/approval, required notices, permitted assets and provider policies. Vercel/Render/Supabase/Gemini remain hosting candidates whose current free-tier limits must be verified; R$0 hosting is not guaranteed now. Publication, remote pushes, paid services and submissions require explicit owner authorization.

Independent project, not affiliated with or endorsed by Riot Games. Teamfight Tactics and Riot Games are trademarks of their respective owners.


The subsequent [HTTP 503 follow-up](docs/verification/gemini-transient-503.md) verified a successful real fictional-demo Coach `3.3.0` turn and improved explicit failure/retry feedback. This does not establish permanent provider availability or general answer quality.

Coach `3.3.1` also corrects request context growth after combining match and retrieval tools: repeated scope warnings are suppressed before optional old memory, preserving current questions/evidence and existing quotas. See [context-budget verification](docs/verification/coach-context-budget.md).

## Observed final-board patterns

In local mode, open **Visão geral → Padrões dos quadros finais** and select your history or collected lobbies. Groups compare champion/stars/item multisets, roster/active-trait tiers or final level, with sample sizes and separate version/queue scope. Refreshing a real profile with a valid private Riot key also captures its complete standard lobbies without opponent names/PUUIDs or opponent-history queries. The existing short sync cache still applies. No generation is required to browse these statistics.

Coach `3.3.0` introduced queries over those aggregates; Insights `2.1.0` introduced compact personal build observations. This is a structured statistical source alongside the curated RAG, not a current-meta feed or a causal explanation. Official reviewed costs/unlocks are used only for compatible known set/patch pairs. Public fixture mode keeps these private APIs blocked. See [ADR 0013](docs/decisions/0013-observed-final-board-corpus.md), [verification](docs/verification/observed-patterns.md) and [lesson 18](docs/learning/18-observed-patterns.md).

## Durable private reference processing

[ADR 0017](docs/decisions/0017-durable-reference-processing.md) adds persistent jobs/checkpoints, a separate worker, shared Riot pacing, disk-backed bounded aggregation and staged atomic publication. Coach `3.8.0` pins one reference per turn, uses shared champion-name resolution and validates declared numeric meta claims. Both sides of unit comparisons require support. Builds can be filtered by item-record count; reviewed metadata coverage stays explicit.

For queued processing, set `META_EXECUTION_MODE=worker` in the root `.env`, restart the API and run this in another terminal (the owner's current local configuration uses worker mode):

```powershell
.venv/Scripts/python.exe scripts/run_meta_worker.py
```

The API, web and worker are independent processes. An idle worker does not collect or generate anything; Coach reads published results even when the worker is stopped. With the API and worker running, reprocess existing data without provider calls:

```powershell
.venv/Scripts/python.exe scripts/collect_meta.py --rebuild --set 19 --wait
```

`--wait-seconds` bounds CLI waiting without cancelling the job. Worker mode sends rebuilds to `/api/internal/meta/jobs/rebuild`; `/capacity` and `/jobs` remain private operational APIs. Interrupted running jobs pause and require an explicit new rebuild/resume; queued jobs represent earlier explicit requests. `META_EXECUTION_MODE=embedded` retains the original simpler local workflow.

Current acquisition limits remain unchanged. Independent `META_MAX_*`, `META_SOURCE_CAPACITY`, `META_SOURCE_BATCH_SIZE`, `META_MAX_GROUP_ROWS` and `META_COMPUTE_SECONDS` settings permit reviewed future capacity profiles; they do not grant Riot access. The normal compute deadline is 120 seconds. Do not expand collection just because a schema accepts a larger number. An approved larger key, measured dataset/storage sizes and provider limits are separate requirements.

See the [runbook](docs/deployment/operations.md), [actual checks and measurements](docs/verification/durable-reference-processing.md) and [Portuguese lesson 21](docs/learning/21-processamento-duravel.md). The owned 10,000-game synthetic workload took about 72 seconds with a repeated small catalog; it is not a regional capacity benchmark. Live PostgreSQL and new real-model semantic quality remain unverified.

### Reliable numeric answers

Coach `3.9.0` uses short references to current-turn reference metrics; Python renders the displayed numbers and records their exact canonical sources. If numeric validation still fails, a usable latest reference query can be delivered as verified results with a clear interpretation-failure notice. Rejected model prose is discarded, the actual failed execution remains recorded and no extra provider request is made. Source/security checks, personal-window coverage, missing-data behavior and provider errors retain their controls. Old saved messages stay unchanged. See [verification](docs/verification/numeric-answer-delivery.md) and [lesson 21](docs/learning/21-processamento-duravel.md).

## Contextual high-elo reference — earlier milestone

Coach `3.7.0` can query saved high-elo statistics for items/builds inside a composition core, observed unit variations, active synergy tiers, final-lobby contention, consistency/risk and approximate mean-placement uncertainty by lobby. Diagnostics `2.3.0` interprets the richer existing reference. Character/trait names are resolved locally; a specific core uses its returned key. The core remains an approximate grouping, and associations do not establish ideal items or causal impact.

Materialization v2 reuses the existing tables. Explicitly upgrade a retained reference with the local API running:

```powershell
.venv/Scripts/python.exe scripts/collect_meta.py --rebuild --set 19
```

The actual 487-game sample was rebuilt in 12.679 seconds without new acquisition or inference. Original rows and base counters were preserved. Queries read published groups; neither chat nor startup triggers recalculation. See [ADR 0016](docs/decisions/0016-contextual-reference-statistics.md), [verification](docs/verification/contextual-reference-statistics.md), [runbook](docs/deployment/operations.md) and [lesson 20](docs/learning/20-contextual-statistics.md). Unknown patch/cost coverage, broad real-model strategic evaluation and public live access remain separate work.
