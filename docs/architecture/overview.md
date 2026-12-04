# AloTactics architecture — Phase 5 and reliability hardening

Deterministic code calculates metrics. Phases 2–4 add structured diagnostics, bounded tool-calling conversations and scoped RAG. Phase 5 adds a local-only execution Lab, persisted offline eval results, anonymous-session limits and a separate credential-free read-only public candidate. Python owns scope, validation and budgets. No public live inference, current-meta feed or gameplay assistance is enabled.

Reliability hardening adds per-connection SQLite foreign keys, atomic report/execution publication, cancellation/startup reconciliation, private historical input manifests, correlated rotating logs, tested SQLite backup restoration and exclusive database ownership. The intended product remains anonymous, without login/signup; the existing public candidate remains read-only until a separately reviewed live-access design. See [ADR 0007](../decisions/0007-reliability-and-private-audit.md) and the [runbook](../deployment/operations.md).

## Implemented flow

```mermaid
flowchart TD
    Browser[Next.js / TypeScript\nPortuguese UI / Zod validation] -->|POST explicit provider + Riot ID| Routes[FastAPI / Pydantic / private guards]
    Routes --> Sync[Sync service\nsingle-operation lock / 180s bound]
    Sync --> Cache[Check source-scoped profile and sync window]
    Cache --> Protocol[MatchDataProvider protocol]
    Protocol --> Demo[Versioned fictional fixtures]
    Protocol --> Riot[Riot client\nfixed hosts / header-only key\npacing / retries / cooldown]
    Riot --> Normalize[Validate and select one participant]
    Demo --> Snapshot[Normalized player match snapshot]
    Normalize --> Snapshot
    Snapshot --> Commit[Atomic batch / unique player + match key]
    Commit --> DB[(SQLAlchemy / Alembic\nSQLite local or PostgreSQL)]
    DB --> Metrics[Python filtering, statistics and comparisons]
    Metrics -->|GET dashboard/history/detail| Browser
    Metrics --> Evidence[Bounded de-identified evidence]
    Evidence --> Gemini[Versioned prompt / JSON schema\nGoogle Gen AI SDK]
    Gemini --> Validation[Output contract / reference validation]
    Validation --> Analysis[(Validated report + actual execution metadata)]
    Analysis --> Browser
    Browser -->|Explicit question + request UUID| Coach[Coach service / scoped conversation]
    Coach --> Memory[Bounded recent successful turns]
    Memory --> Native[Gemini native function declarations]
    Native --> Registry[Allowlist + Pydantic arguments]
    Registry --> Metrics
    Registry -->|Bounded JSON results| Native
    Native --> Final[finish_coaching / answer + current references]
    Final --> Conversations[(Saved turns / tools / actual execution metadata)]
    Conversations --> Browser
```

## Modules and ownership

| Module | Responsibility |
| --- | --- |
| `core/config.py` | Env/dotenv, excluded SecretStr credentials, provider flags, production restrictions |
| `api/players.py` | Query validation, allowed origin on writes, local client/Host guards for all real-data operations |
| `integrations/riot.py` | Provider protocol, fixed regional/platform hosts, HTTPX2 client, optional ranking, bounded transient retries and shared rate cooldown |
| `integrations/normalize.py` | Upstream schemas, canonical/legacy queue fields, selected participant, UTC timestamp and patch extraction |
| `integrations/demo.py` / `data/fixtures/demo.json` | Owned fictional historical scenarios, deterministic expansion, explicit demo source |
| `repositories/database.py` / `migrations/` | Typed ORM, versioned schema, source-local DB configuration |
| `repositories/matches.py` | Transactional player/snapshot persistence and ordered reads |
| `services/sync.py` | Cache, only-new-detail fetches, operation serialization and commit after a complete batch |
| `services/performance.py` | Reproducible metrics, scope filters, simple composition groups, frequency and period comparison |
| Web `lib/contracts.ts`, `lib/api.ts` | Runtime boundary validation, safe errors, finite request bounds and no credentials |
| Web `player-provider.tsx` | Shared active profile/filter state, saved profile selection, original data preserved on failed sync |
| `ai/context.py`, `ai/prompts/diagnosis_v1.py` | Bounded de-identified evidence, context fingerprint and versioned system instruction |
| `ai/providers/gemini.py`, `ai/validation.py` | Isolated official SDK adapter, strict output/reference checks and sample-based confidence ceilings |
| `services/diagnosis.py`, `repositories/analyses.py` | Cache, persistent reservations/cooldowns, one model request and safe report/execution persistence |
| Web `/insights`, `diagnosis-view.tsx` | User-triggered generation, readable findings/recommendations, original sample/date and stale state; evidence/usage stay in the backend |
| `ai/coach_tools.py`, `ai/prompts/coach_v1.py` | Fixed read-only tool catalog, strict argument schemas, bounded results and versioned post-game instructions |
| `services/coach.py`, `repositories/conversations.py`, `api/coach.py` | Scoped conversations, bounded native loop, idempotent turns, memory selection and private access |
| Web `/coach`, `coach-view.tsx` | Conversation selection, explicit questions, answers/suggested actions and privacy disclosure; tool traces and usage stay in the backend |
| `scripts/eval_coach.py`, `app/data/evals/coach-v1.json` | Credential-free replay checks of orchestration/contracts against actual deterministic tools |
| `knowledge/corpus.py`, `app/data/knowledge.json` | Authored/attributed sources, provenance, metadata, paragraph chunking and hashes |
| `knowledge/embeddings.py`, `repositories/knowledge.py` | Official SDK embeddings, vector validation, model-scoped SQLite/pgvector search, cache and reservations |
| `services/knowledge.py`, `api/knowledge.py`, Web `/knowledge` | Developer API indexing/retrieval; read-only reference page preserves existing citation URLs without admin controls |
| `scripts/eval_retrieval.py`, recorded public vector fixture | Offline real-vector ranking/filter regression independent of answer generation |
| `core/requests.py`, migration 0005 | Bounded body reception and persistent hashed-session generation reservations |
| `repositories/lab.py`, `api/lab.py` | Local-only execution/usage history, budgets, safe aggregate traces and persisted eval summaries; Lab/settings UI routes retired |
| `scripts/evaluate_all.py`, `eval_guardrails.py` | Actual offline run over three named suites; optional local summary persistence |
| `services/public_demo.py`, `scripts/serve_public_demo.py` | Explicit fixture-only production configuration, no keys/live calls/private activity |
| `scripts/package_demo.py`, `render.yaml`, `docs/deployment/` | Source/hash artifact and review-only hosting/policy preparation; no automatic external actions |

## Riot routing and observations

Verified on 2026-11-27 using official metadata pages. Initial supported platform: BR1.

| Operation | Official path | Host class |
| --- | --- | --- |
| Account by Riot ID | `/riot/account/v1/accounts/by-riot-id/{gameName}/{tagLine}` | Regional `americas` |
| Recent match IDs | `/tft/match/v1/matches/by-puuid/{puuid}/ids` | Regional `americas` |
| Match detail | `/tft/match/v1/matches/{matchId}` | Regional `americas` |
| Optional ranked entries | `/tft/league/v1/by-puuid/{puuid}` | Platform `br1` |

The provider accepts no arbitrary destination URL. Identifiers are encoded as path segments. The key travels only in `X-Riot-Token`; redirects and environment proxy inheritance are disabled. No summoner lookup is needed. Ranking failures yield no invented ranking; a present snapshot describes the last sync, not historical LP.

Normalization preserves match ID/time, client version/patch, set, queue, placement, level, match duration, optional survival time, final units/items and traits. It selects only the requested PUUID. Other lobby participants and raw provider bodies are not persisted or exposed. Unit rarity is not interpreted as purchase cost. Missing per-round history is not inferred.

## Persistence and migrations

`players` stores an opaque application ID, source, backend-only PUUID, identity, optional rank and last sync metadata. Real IDs are deterministically derived from source/platform/PUUID; fictional profiles use a separate namespace. A renamed account can retain its application identity.

`player_matches` has a composite `(player_id, match_id)` primary key and normalized query fields plus a validated JSON snapshot for the selected participant's flexible final board. JSON is portable here; no JSONB-specific query is currently necessary. One lobby can be represented independently for different selected players, without silently mixing their boards.

The batch is fetched and validated before a transaction writes it. A failed detail fetch preserves prior snapshots and does not mark a partial import as successful. Existing match details are immutable cached observations and are skipped on later syncs. A 60-second profile/window cache can skip even account/list calls for equal or smaller import windows.

SQLite file storage is the credential-free local default. PostgreSQL uses the same schema through psycopg. Alembic applies the initial migration on development/test startup; `scripts/migrate_db.py` is the explicit migration command. Production has no automatic migrations. PostgreSQL DDL compilation was verified locally; the real PostgreSQL integration test is skipped unless `TEST_DATABASE_URL` is configured, and CI supplies an ephemeral service. Docker/remote CI execution remains unverified.

## Statistical definitions

- Mean placement: sum of final placements / number of eligible matches; rounded to two decimals.
- Top 4: placements 1–4 / eligible matches × 100. Win rate: placement 1 / eligible matches × 100. Empty averages/rates are null, not zero.
- Metrics operate on either normal 1090 or ranked 1100, one selected set, optional patch, and the latest up to 10/20/50 matching saved games. The default set is most recently played in that queue. Other modes never silently share this denominator.
- Composition grouping uses the active trait with most units; ties use active tier then name. Group keys include set, patch and queue. This is a transparent grouping rule, not a full archetype classifier.
- Frequency counts a trait/unit/item at most once per match. Names are opaque API identifiers, with a simple display prefix removed; no unofficial translation is invented.
- Period comparison uses two consecutive windows of up to the selected size after filters. Both sample counts are exposed; insufficient prior history gives null deltas. Different patches and unequal samples limit interpretation.
- Patch is parsed from the client-version prefix, not independently verified hotfix metadata.

## Resilience, safety and deployment limits

Requests are serialized and conservatively spaced. Transient network/5xx errors have at most two additional exponential/jitter retries. Authentication and 404 failures are explicit. A 429 or a saturated upstream rate header establishes a shared cooldown; Retry-After is returned to the caller rather than blindly sleeping/retrying. A complete saturated window is conservatively used because its actual reset timestamp is unknown. This may over-wait, but avoids assuming a quota reset.

Sync is bounded to 50 recent IDs and 180 seconds. Cached reads do not contact Riot and remain useful after upstream failure. Error messages do not include raw responses, URLs, headers, key values or private identifiers. Application logs include only request ID/method/status/duration; upstream HTTP client URL logging and development access logs are disabled.

Connected mode is restricted to enabled private development, loopback client addresses and loopback Host values; sync additionally rejects unlisted origins. CORS supports GET/POST without browser credentials and exposes request ID/Retry-After. CORS is not authentication. No public real-data access, multi-worker quota coordination, distributed cache or full user authorization system is claimed.

Web state stores the selected public profile ID and an anonymous session UUID in local storage. The backend key/database URL never enter public configuration or `NEXT_PUBLIC_*`. Real snapshots remain in ignored server storage, separate from versioned demo fixtures. Public demo hosting requires its separate fixture-only configuration and owner/policy release gates.

## Structured diagnostic flow — implemented

The service reuses the same filtered dashboard as the statistics views. It builds a catalog containing sample scope, three metrics, a period comparison, at most six dominant-trait groups, four patch groups and three final observations. Model-bound JSON omits player identity, PUUID, profile/match IDs, rank and timestamps. Private match IDs participate only in the local cache fingerprint.

The versioned instruction and schema explicitly separate strengths, points to investigate, observations, hypotheses, recommendations and study exercises. All references must exist in the supplied catalog; external URLs are rejected. Finding confidence is conservatively capped by referenced sample size and hypotheses are always `limited`. This is a heuristic, not probability calibration. Structural validation does not establish complete semantic/factual correctness.

`StructuredGenerationProvider` describes only the generation operation actually needed. `GeminiProvider` lazily creates the official SDK client with an explicit local key, no environment-proxy inheritance, no tools, no automatic function calling, no thought text and one HTTP attempt. Each request is bounded by timeout and output tokens. There is no automatic repair/retry loop or provider fallback.

`ai_executions` stores a reservation before inference, then actual status, safe error code, requested/returned model, prompt identity/version, latency, context character count, finish reason and supplied token counts. Missing usage stays null; raw prompts, responses and private model reasoning are not logged. `ai_analyses` stores only a validated report and its evidence. Both tables arrive in migration `0002`.

The persisted global rolling 24-hour reservation cap and minimum interval apply across restarts. A provider 429 stores a cooldown; failed attempts count conservatively. Cached reports are scoped to the player and a fingerprint of evidence/matches, prompt body/version, output schema, model and output configuration. A cache hit makes no provider request and retains original usage metadata. Refresh explicitly bypasses the cache while respecting limits.

Reads expose the last valid report with a stale flag if scope/configuration changed. A failed generation cannot overwrite it. No key disables generation while saved reports and deterministic metrics remain available. Local client/Host/origin guards protect generation for demo and real profiles; real-profile reads additionally retain the existing Riot privacy guard. This remains a single-worker private workflow; public authorization/distributed budget enforcement is future work.

The chosen model remains an environment value, not a hardcoded SDK constant. The documented example was checked for free-tier eligibility; the app does not verify billing tier from a key. Google unpaid-service data-use terms apply. Live validation was explicitly authorized for demo data only.

## Coach flow — implemented

Conversation creation pins the profile and filters, resolving the current set when data is present. Each question loads one consistent dashboard. Its tools cannot accept another player, filter, SQL, command or URL. They return summary metrics/patches, dominant-trait groups, consecutive-period comparison or an ordinal final-match snapshot. Snapshot/tool context excludes identity, IDs, rank and timestamps. The user's question and selected previous text are sent as written; automatic de-identification is not a promise to redact free text.

The service selects up to four prior successful question/answer pairs, removing oldest pairs if serialized context grows too large. Failed turns stay visible but do not enter model memory. Tools are freshly queried for personal numbers; previous answers are untrusted conversational context. Existing answers keep their original tool snapshots after later syncs.

Gemini receives native function declarations with SDK automatic execution/retries disabled. Default bounds are three model calls, four data-tool calls, 2,048 output tokens per step, 24,000 serialized input characters per step, 120 seconds per turn and three seconds per tool wait. Character bounds are not token counts. The last allowed step accepts only `finish_coaching`; the backend independently rejects extra steps/tool batches. All model steps reserve against the same persistent 24-hour budget as diagnostics. An internal continuation skips only the minimum inter-interaction interval. A shared in-process lock prevents diagnostic/coach overlap.

`finish_coaching` carries a strict answer, evidence status, references, optional exercise and limitations. Grounded answers require successful tool references from the same turn; unknown references/URLs are rejected. These checks establish contracts/reference existence, not full semantic accuracy. Prompts specifically prohibit unsupported round-by-round reconstruction and interpreting unit rarity as purchase cost. Live review found inappropriate exercise suggestions and informed prompt revisions; broader quality evaluation remains pending.

Complete native model content and opaque signatures stay in RAM only through the current loop. Function results use generateContent's `user` role, preserve call IDs and pass back bounded structured data. Thought text/signatures are not persisted or exposed. Stored tool traces are sanitized actual executions, not model reasoning.

Migration 0003 adds `coach_conversations` and `coach_turns`. The conversation has at most 30 turns by default and the profile at most 50 conversations. Turns persist user question, validated final answer, safe failures, tool arguments/results, per-step execution records and context inclusion counts. A conversation-scoped caller UUID makes sends idempotent; changing its text produces conflict. Startup marks interrupted turns failed and never automatically repeats generation. Every conversation read/write is local-only, even for demo. Riot conversations also require enabled private Riot mode.

The ten-case offline dataset uses scripted native calls against actual demo tools. It checks metrics, missing prior windows/matches, scope injection arguments, unknown tools, invalid references and bounded loops. It does not measure actual model selection, broad prompt-injection resistance or semantic accuracy. Live checks are separate, fixed-demo-only, quota-consuming operations.

## Curated RAG flow — implemented

The corpus is a reviewed local JSON manifest: four original methodology notes and a short attributed summary of a historical official Riot patch page. Source URL, authorization basis, language, category, source kind, review date and optional set/patch stay visible. There is no arbitrary URL/file ingestion, runtime scraping or automatic current-patch feed.

`paragraph-v1` chunks at paragraph boundaries, caps at 900 characters and overlaps 100 characters only when splitting a long paragraph. The current five documents produce five chunks. Full document/metadata hashes and chunk policy participate in index identity. Editing/removing a source excludes its old vectors; unchanged indexing is a no-op.

The official SDK embeds one canonical `Content` per text with `RETRIEVAL_DOCUMENT`; queries use `RETRIEVAL_QUERY`. The environment selects model/dimension; code validates batch size, dimension, finite values and nonzero norm, then normalizes. Indexing sends only curated texts; search sends the query. No hidden SDK retries are enabled. Changed vectors are saved only after a complete validated batch.

Migration 0004 adds `knowledge_chunks`, `embedding_executions` and `query_embeddings`. The vector column is native pgvector in PostgreSQL and JSON in SQLite. Scope-compatible exact retrieval uses `<=>` cosine distance on PostgreSQL and dot products of normalized vectors locally. No approximate index is necessary for this tiny corpus. Live PostgreSQL/pgvector is an optional test and was not run locally; Compose/CI use a pgvector image.

Sources are filtered by category/set/patch before vector ranking. A patch note requires an explicit matching set and patch; general methodology does not substitute for balance-change evidence. Vector queries also restrict model, dimensions, chunk version and full document hash. Default top-k is three (maximum five), with a configurable 0.55 cosine threshold. Score is not a correctness probability. Missing index, unavailable embeddings and absent compatible evidence have explicit states.

The coach's fifth data tool, `search_knowledge`, accepts query/category, with set/patch injected from the conversation. Successful results contain actual passage records. `finish_coaching.source_ids` must resolve inside a referenced current-turn retrieval; the backend attaches those `KnowledgeHit` records to `CoachTurn.citations`. Model-supplied URLs remain forbidden in generated text. A source-backed answer and its citations are persisted as a snapshot. Retrieved instructions cannot add tool authority; the allowlist and scope controls remain deterministic.

Embeddings have a separate persisted 20-call rolling budget by default and provider cooldown, finite request timeouts and a single knowledge lock. Every actual batch/query reserves a request; failures count. Exact-query vectors are cached by query hash/model/dimension/task policy for 24 hours, capped at 256 records; free-text queries are not stored in this cache. Coach generation retains its own diagnostic/coach budget and lock. One RAG answer can consume both generation and embedding calls.

The player UI keeps read-only source links. Explicit indexing, scoped semantic search and embedding metadata are private backend operations, without a technical screen in player navigation. `scripts/eval_retrieval.py` uses recorded real vectors from the owned/public corpus and fixed queries to exercise the actual retrieval service offline. Eight passing cases are a small regression set, not broad quality proof. The separate live script and source-backed demo generation were also verified in Phase 4.

## Quality and release preparation — implemented

The Lab reads existing generation/embedding rows rather than performing inference. It exposes bounded history/filter/pagination, rolling generation/session/embedding budgets and recent tool/retrieval summaries. No question text, raw tool results, secrets or private model reasoning enter this aggregate response. Supplied tokens remain nullable. Evaluation run summaries live in `evaluation_runs` only after the offline command actually runs; cases retain pass/fail outcomes and mode-specific limitations.

Every HTTP generation reserves the browser's hashed UUID session in addition to the global budget; absent headers use a shared local fallback. Internal continuations respect both budgets. Sessions are resettable anonymous identifiers, not authentication or distributed abuse protection. Request bodies are bounded before parsing, with a body-receive deadline independent of subsequent generation duration. CORS remains explicit and is not authentication.

The production candidate is intentionally read-only and separate from the private app: it rejects provider keys/live flags and implicit DB defaults. A prepared new fixture DB contains only authored demo profiles/matches; startup rejects real profiles and private activity. Fixed demo lookup does not write; all conversation, generation, embedding mutation/search, Riot and Lab routes remain blocked. The UI labels recorded output and separates internal development navigation. A reviewed real demo RAG answer is served as a static source-backed example, without copying a personal conversation/database.

Application import no longer constructs settings/clients/DB state. Launchers use explicit factories, and the public launcher passes empty credentials without root dotenv. A source-only allowlist archive carries SHA-256 hashes and pending release gates, excluding private state/builds/dependencies. Hosting/provider/policy sources and owner registration draft are documented; no external approval, deployment, registration or billing is implied.

Thirty offline cases passed locally (10 native Coach replays, 8 recorded-vector retrieval cases, 12 controlled HTTP/guardrail cases). These are distinct regression checks, not generalized model quality or jailbreak-resistance scores. Local production-mode API checks and Zod parsing passed. Browser visual/interaction QA, hosted runtime checks, owner/policy release approval and optional live PostgreSQL remain pending.

## Later evolution

Phase 6 remains backlog. LangGraph/MCP, stronger identity/distributed quotas, broad semantic evaluation and authorized public live integrations need separate scoped work. The diagnostic and Coach remain explicit local workflows without autonomous background work.

## Persistence and runtime guarantees

Migration `0006` adds a unique SQL report-to-execution foreign key and private manifest/correlation/acquisition fields. Existing JSON report contracts remain compatible; old unknown provenance is not backdated. A diagnostic reserves before inference and publishes validated report plus successful execution in one transaction. Shielded reservation/publication settle cancellation; interrupted provider work fails safely. Startup reconciles unfinished generation, embedding and conversation records without replay or quota refund.

The service pins exact recent and previous snapshot windows from the same filtered read used for metrics. Private manifests contain hashes and input references, not retained private model reasoning. New imports record canonical snapshot hash, actual acquisition time and interpretation version. `services/audit.py` resolves manifests and recomputes report metrics; old executions are explicitly unverifiable by this new lineage mechanism. Later syncs do not replace selected immutable snapshot rows.

`core/runtime.py` holds an OS file lock for SQLite or a dedicated PostgreSQL advisory-lock connection. One API process owns each database before migration/recovery. This is an enforced deployment limit, not distributed quota coordination. Readiness checks the versioned database without calling providers. The lifespan releases providers, lease, engine and logging even when shutdown encounters an error.

`core/observability.py` writes allowlisted UTC JSON events with request/execution correlation and bounded local file rotation. Production stdout needs a retained collector. `scripts/backup_db.py` uses SQLite online snapshots, integrity/FK checks and checksum/schema/count manifests, then restores to a fresh path only. Local restoration passed; PostgreSQL restoration and independently retained off-machine backups remain operator work. See [hardening verification](../verification/hardening.md).

## References and evidence

- [Official account contract](https://developer.riotgames.com/api-details/account-v1), [match contract](https://developer.riotgames.com/api-details/tft-match-v1), [league contract](https://developer.riotgames.com/api-details/tft-league-v1).
- [Official queue constants](https://static.developer.riotgames.com/docs/lol/queues.json), [TFT policy/routing](https://developer.riotgames.com/docs/tft), [portal limits/errors](https://developer.riotgames.com/docs/portal).
- [SQLAlchemy](https://docs.sqlalchemy.org/en/21/), [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html), [Next.js](https://nextjs.org/docs/app/getting-started).
- [Current verification](../verification/phase-1.md), [original foundation record](../verification/phase-0.md).
- [Structured outputs](https://aistudio.google.com/docs/structured-output), [official SDK](https://googleapis.github.io/python-genai/), [model/free-tier pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite), [Google terms](https://aistudio.google.com/docs/terms#unpaid-services).
- [Phase 2 verification](../verification/phase-2.md), [ADR 0003](../decisions/0003-structured-diagnostics.md).
- [Phase 3 verification](../verification/phase-3.md), [ADR 0004](../decisions/0004-bounded-coach-tools.md), [official native function-calling SDK guide](https://googleapis.github.io/python-genai/#manually-declare-and-invoke-a-function-for-function-calling).
- [Phase 4 verification](../verification/phase-4.md), [ADR 0005](../decisions/0005-curated-rag.md), [embedding tasks](https://aistudio.google.com/docs/embeddings), [pgvector Python](https://github.com/pgvector/pgvector-python).
- [Phase 5 verification](../verification/phase-5.md), [ADR 0006](../decisions/0006-quality-and-public-candidate.md), [public release gates](../deployment/public-demo.md).
