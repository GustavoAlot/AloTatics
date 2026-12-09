# Public demo candidate — review before hosting

This guide covers the original fictional-data candidate. For the owner-authorized
frozen real-data candidate, use [the separate portfolio preview](portfolio-preview.md).

Reviewed 2026-11-27. This is a preparation guide, **not a deployed service or approval record**. The owner has not authorized publication, remote push, account creation, billing or external submissions.

## What this candidate serves

- Two fixture profiles and deterministic match metrics/history.
- A real source-backed Coach answer recorded during authorized demo validation, explicitly labeled as recorded. No interactive public generation.
- Read-only authored notes and a short attributed historical patch summary.
- A plain-language data/privacy page.

Production rejects provider keys, live AI flags and implicit default databases. Startup rejects a database with real profiles, conversations, AI executions/reports, query cache or evaluation activity. The public launcher ignores root `.env` and explicitly passes empty provider credentials. Fixed demo lookups are cached reads; arbitrary accounts cannot create records. Direct requests to Lab, conversations, generation, indexing and semantic search are blocked. UI hiding is not the security boundary.

## Review/run locally

```powershell
# Uses a NEW isolated fixture-only database, never a copy of .artifacts/alotactics.db.
.\.venv\Scripts\python.exe scripts/serve_public_demo.py --database .artifacts/public-review.db --port 8001 --origin http://127.0.0.1:3001
# Separate terminal: actual HTTP checks of read-only/public boundaries.
.\.venv\Scripts\python.exe scripts/check_public_demo.py
```

The launcher creates a missing database explicitly from owned fixtures, then starts the production-mode app. It never overwrites an existing file; existing databases must pass the public-content check. Local development remains on its original 3000/8000 processes with private data.

For an isolated web preview, use another checkout of the reviewed source artifact and install its locked dependencies. Set `NEXT_PUBLIC_API_URL=http://127.0.0.1:8001` **before building**, then run Next on 3001. This variable is compiled into the client bundle. Do not reuse a private build and assume a runtime environment change will replace its public API URL. The public browser UI has not been visually tested in this session.

## Source artifact

```powershell
.\.venv\Scripts\python.exe scripts/package_demo.py --output .artifacts/public-demo-candidate.zip
```

The archive has an explicit source/config/document allowlist and a SHA-256 manifest. It excludes `.env`, `.git`, dependencies, build output, private DBs, logs and `.artifacts`; the existing demo answer is an intentionally reviewed public fixture, not a database export. No archive is published automatically. Repackage after source changes using a new output name; never deploy an old archive while citing new verification results.

## Hosting configurations prepared, not executed

| Service | Candidate configuration | Checked free-tier limitation / failure mode |
| --- | --- | --- |
| Vercel | Import the reviewed repository with root `apps/web`; install locked npm workspaces, Next build; public `NEXT_PUBLIC_API_URL` points to HTTPS backend | Hobby has finite feature quotas; exceeded usage can require waiting for renewal. Check account eligibility and [Hobby limits](https://vercel.com/docs/plans/hobby) / [fair use](https://vercel.com/docs/limits/fair-use-guidelines) immediately before deployment. |
| Render | `render.yaml` is a **review-only** blueprint for separate Python API and Node Next.js services; set `WEB_ORIGIN` on the API and build-time `NEXT_PUBLIC_API_URL` on the web | The fixture DB is temporary and regenerable; no durable user data belongs there. Review current [free-service limits](https://render.com/docs/free) and account eligibility before provisioning. Cold-start/offline UI remains possible. |
| Supabase | Optional future persistent PostgreSQL/pgvector; no account/project/credential configured | Free tier currently includes 500 MB database storage and pauses after one inactive week. Review limits and extension availability, then run real PostgreSQL checks before claiming compatibility. [Pricing](https://supabase.com/pricing), [pgvector docs](https://supabase.com/docs/guides/database/extensions/pgvector). |
| Gemini | No keys or live requests in this public candidate; configured only in private local development | Project/model quotas differ across requests and input tokens. Local limits cannot increase Google quotas; quota errors must preserve saved output. [Rate limits](https://aistudio.google.com/docs/rate-limits). |

Free plans are conditional, change over time, and are not an unlimited-cost guarantee. No payment method, paid upgrade or automatic charge configuration was enabled. Hosted runtime tests remain pending.

The 2026-12-04 hardening update adds both services and `/health/ready`, but does not provision them. Native fields were checked against the [Next.js guide](https://render.com/docs/deploy-nextjs-app) and [Blueprint specification](https://render.com/docs/blueprint-spec). See [operations](operations.md) for one-process ownership, migration, retained logging and backup/restore. The owner wants anonymous public use without signup; this candidate still blocks live inference until its separate policy/privacy/access and consumption design is implemented and approved.

## Policy and privacy review

Riot's TFT policy requires registration for player-facing products even without official API use. Post-game educational analysis is within its described acceptable space; dynamic real-time prescriptions are prohibited. Personal keys cannot be used as public product credentials; public real-account history needs the relevant approved integration/RSO. These observations do **not** mean Riot has registered or approved AloTactics. Owner review/submission remains pending. [Official TFT policy](https://developer.riotgames.com/docs/tft), [portal guidance](https://developer.riotgames.com/docs/portal), [general policy](https://developer.riotgames.com/policies/general).

The footer states independence/no endorsement. Reviewed official Data Dragon metadata supplies localized labels and CDN portraits/icons, fetched through the site's image optimizer; the source archive includes metadata/provenance, not a private match export. The public candidate uses authored fictitious data, owned methodology notes and an attributed brief historical summary. It collects no chat input or Riot IDs and sends no visitor content to Google. Hosting may keep technical access logs; `/privacy` explains image fetching and implemented data behavior without claiming legal certification.

Gemini's terms restrict API clients directed at or likely accessed by under-18 users and describe unpaid-service content use. Any future public live-AI design needs an explicit audience/privacy/terms decision in addition to real authorization and consumption controls. This candidate avoids public live provider calls. [Google terms](https://aistudio.google.com/docs/terms).

## Remaining release gates

1. Owner reviews the exact source archive, recorded example and intended audience; chooses a hosting account/URL and approves external actions.
2. Owner resolves Riot registration/policy requirements and source/privacy notices for the actual publication. The prepared [registration draft](riot-registration-draft.md) has not been submitted.
3. Browser visual/responsive/keyboard QA and actual hosted smoke/CORS/TLS checks pass. Live PostgreSQL/pgvector remains a separate gate if that backend is selected.
4. Only then publish/push using the reviewed artifact; recheck provider/account terms at that time. Publication is not authorized by starting Phase 5.
