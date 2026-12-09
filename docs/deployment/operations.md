# Runtime, audit and recovery

This runbook describes implemented local operations and the review-only demo candidate. No hosting account, remote repository, paid service or public live inference is configured by these commands.

For the owner-authorized real-data recorded portfolio, use the separate
[single-command production preview](portfolio-preview.md). It reads a reviewed
export, not the development database, and leaves the local integration untouched.

## Start and health

From the repository root in two PowerShell terminals:

```powershell
.\.venv\Scripts\python.exe scripts/dev_api.py
npm.cmd run dev
```

Open `http://localhost:3000`. The API is on `http://localhost:8000`; `/health` is process liveness and `/health/ready` verifies DB reachability and schema revision `0009`. Readiness never calls Riot or Gemini. The launcher refuses an occupied port. Startup also refuses another API holding the same database, even on another port.

The supported topology is one API owner, one Next.js process and, in reference worker mode, one separate reference worker. Uvicorn reload is for development only. Do not add API workers/replicas or delete `.server.lock` to bypass an active process. OS/advisory ownership is released when its connection/process exits; the SQLite lock file can safely remain on disk. PostgreSQL ownership requires a direct connection or session-pooling mode, not transaction pooling.

For an interactive local session, keep each server in its own terminal. Ctrl+C stops the process attached to that terminal; stopping `collect_meta.py --wait` only stops its HTTP polling, not the API, worker or queued work. A server started separately in the background also survives Ctrl+C in another terminal. Pause active work through the private job API before stopping its worker. Prefer foreground servers for ordinary development; do not leave hidden validation servers running without telling the owner. When investigating an occupied port, identify the command, parent/child tree and project path before stopping anything; never terminate all Python/Node processes or the Codex runtime.

The existing ignored `.env` enables private local integrations; the public launcher ignores it. No login/signup is needed for the implemented local app or read-only demo. Anonymous public live analyses remain a separate, unimplemented release scope.

## Migration and backup

Development/test startup runs migrations automatically. Elsewhere, stop the API and take a backup first. Do not migrate while another API owns the database.

```powershell
# Every output must be NEW. Backup uses a consistent SQLite online snapshot.
.\.venv\Scripts\python.exe scripts/backup_db.py create --source .artifacts/alotactics.db --output .artifacts/backups/pre-change-001.db
.\.venv\Scripts\python.exe scripts/backup_db.py verify --source .artifacts/backups/pre-change-001.db
# Reads the selected backend DATABASE_URL from local configuration.
.\.venv\Scripts\python.exe scripts/migrate_db.py
```

Creation checks SQLite integrity/foreign keys and writes a `.manifest.json` with checksum, revision and table counts. Keep that manifest with the backup. Existing files are never replaced. A failed/partial operation without a valid manifest is not a usable backup. There is a bounded 60-second copy deadline; larger datasets may need an explicitly reviewed procedure.

Backups contain private matches/conversations. Files remain ignored; keep them on protected storage and copy verified backups to an independently retained private location under an owner-approved retention schedule. A second file on the same disk is a recovery drill, not off-machine disaster protection. POSIX creation requests mode `0600`; Windows permissions follow the directory ACL, which the operator must protect.

## Restore safely

```powershell
.\.venv\Scripts\python.exe scripts/backup_db.py restore --source .artifacts/backups/pre-change-001.db --output .artifacts/restored-review-001.db
.\.venv\Scripts\python.exe scripts/backup_db.py verify --source .artifacts/restored-review-001.db
```

Restore targets a new path and verifies checksum, schema, row counts, integrity and references. To adopt a restored database, stop the API, preserve the current file, review the restored schema, point `DATABASE_URL` to its absolute `sqlite+pysqlite:///C:/.../restored-review-001.db` path and run the explicit migration if needed. Start once, verify readiness and inspect saved profiles/reports before resuming generation. The tool intentionally cannot overwrite the current DB. Migration `0006` has no destructive downgrade; restoring a reviewed prior backup is the rollback path.

For PostgreSQL, use an operator-reviewed `pg_dump`/`pg_restore` procedure with protected credentials, compatible tools, a new target database and a real restoration test. SQLite backup tools cannot back up PostgreSQL. Those tools/server are absent locally; no PostgreSQL restoration or hosted durability is claimed.

## Logs and input audit

Development defaults to `.artifacts/logs/api.jsonl`: 5 MB active file plus five rotated archives. `LOG_FILE`, `LOG_MAX_BYTES` and `LOG_BACKUP_COUNT` control this bounded sink. Production defaults to JSON stdout; configure platform retention/collection or a persistent, protected log-file volume if retained operational history is required. Never rely on an ephemeral host filesystem as durable storage.

Use the response `X-Request-ID` to find `request_completed`, `inference_reserved`, `inference_finished` or `analysis_published` events, then their execution IDs to inspect private DB records. Logs contain safe route templates, status/error codes and measured timing, without player identity, question text or keys. A process killed before its final event can leave no completion log; persisted reservations are reconciled at startup without reissuing provider requests. Rotating logs are operational records, not a tamper-proof audit ledger.

```powershell
# Use a real locally stored execution UUID; command is read-only, no provider calls.
.\.venv\Scripts\python.exe scripts/verify_audit.py --execution-id EXECUTION_UUID
```

New diagnostic/Coach executions record private input manifests. Verification checks referenced snapshot hashes; for a published diagnosis it recalculates the saved sample metrics and previous window. A report remains auditable after later imports because its inputs are pinned. Older executions return `legacy_without_manifest`; older acquisition dates are unknown. `source_matches_current=false` signals changed code/locks and requires the corresponding saved source to reproduce historical behavior. Verification is not a semantic assessment of generated advice or a signature against malicious DB edits.

## Explicit private provider check

`GET /health` and `/health/ready` do not test Gemini availability. With local AI already configured and generation authorized, an explicit check consumes **one normal generation reservation**, including on failure:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/internal/provider-check -ContentType application/json -Body '{"mode":"plain"}'
```

The endpoint is local-only, accepts only named owned-text/demo cases, shares the diagnostic SDK client and enforces the same global/session caps, lock, timeout and cooldown. It accepts no key, model, arbitrary text/schema, player or URL. Omitting `X-Session-ID` uses the existing technical session; do not switch sessions to bypass a cap. `json` checks a one-field JSON response. Additional diagnosis experiments are documented in [controlled verification](../verification/gemini-controlled-checks.md). This is independent of the metadata-only Lab and never runs on startup.

A successful check proves only that request completed. A failed check is not proof of exhausted Google quota; inspect actual status/category and request/execution IDs. Missing usage stays unknown. Do not automatically repeat requests or change limits/models to hide failures. The latest investigation restored the temporary session cap and did not establish a permanent solution for normal-route 503s.

## Explicit reference-statistics rebuild

The local private collector publishes materialized outcomes. To add the current contextual/distribution statistics to an already saved reference, first use the existing backup procedure, keep the private API running and invoke:

```powershell
.venv/Scripts/python.exe scripts/collect_meta.py --rebuild --set 19
```

Optional `--patch` selects an exact known patch; omit it for a saved unknown-patch scope. This calls `/api/internal/meta/rebuild`, not collection or inference. The private-access flag remains required, but the operation uses retained source lobbies rather than a provider request. It validates source hashes and completeness, excludes concurrent collection setup, settles publication on cancellation and preserves the previous snapshot on failure. Calculation has a sixty-second bound; the CLI allows 120 seconds including I/O. Startup never triggers rebuild, and repeating a current-version snapshot does not freshen its source-game dates.

New queries are available through Coach or private `/api/internal/meta/query`. Use an exact returned composition key for a specific core; a trait-only filter spans cores. Unknown versions/costs, sparse without-unit samples and insufficient interval support are explicit. See [methodology](../decisions/0016-contextual-reference-statistics.md) and [actual results](../verification/contextual-reference-statistics.md).

## Durable private reference jobs

The current local owner configuration uses `META_EXECUTION_MODE=worker`. Keep the API/web launch commands and add a terminal running `.venv/Scripts/python.exe scripts/run_meta_worker.py`. Restart this worker after Python/configuration changes; it has no auto-reloader. Only one API and one reference worker may own the same database. Public production fixture mode rejects worker operation.

`collect_meta.py --rebuild --set 19 --wait` detects worker mode, queues a job, then polls its specific ID. `--wait-seconds 3600` bounds waiting; it does not change the job. Without `--wait`, the command returns the queued request. A paused/failed result gives a nonzero CLI exit. New/resumed collections also poll their own run IDs. Every start/resume is explicit; the worker recovers interrupted **running** jobs to paused and does not replay them. Queued requests can execute because they were already explicitly submitted.

Private APIs: `GET /api/internal/meta/capacity`, `GET /jobs`, `GET /jobs/{id}`, `POST /jobs/rebuild`, `POST /jobs/{id}/pause`, under the same `/api/internal/meta` prefix. Pausing active work is cooperative: poll until its current bounded operation settles. Heartbeats and safe job errors are persisted; worker events rotate in a separate `meta-worker.jsonl` file beside the API log. Do not log keys, seed identity, user questions or raw provider error bodies.

Normal compute deadline is now 120 seconds: an actual rebuild in the busy application reached the previous 60-second deadline, and the previous reference remained available. Capacity, time, source-storage and request budgets are independent. At raw capacity, work pauses instead of erasing a source pinned by a published reference or resumable run. Review disk/retention and a measured capacity profile before raising limits. The embedded mode remains available by explicit configuration, with the same deterministic calculation and staged publication.

Optional isolated verification tools:

```powershell
.venv/Scripts/python.exe scripts/benchmark_meta.py --games 1000
.venv/Scripts/python.exe scripts/benchmark_meta.py --games 10000
.venv/Scripts/python.exe scripts/verify_meta_worker.py --source .artifacts/backups/your-verified-backup.db --output .artifacts/validation/new-reference-drill.db
```

The drill requires a distinct new output and blanks live credentials/flags for its worker child. `--verify-existing` only rechecks an already completed drill. Retain the original backup and manifest; never point a destructive restore or workload generator at the application DB. See [actual verification](../verification/durable-reference-processing.md) and [ADR 0017](../decisions/0017-durable-reference-processing.md). PostgreSQL reference/job tests require a disposable configured `TEST_DATABASE_URL`; no live local PostgreSQL verification is claimed.

## Review-only deployment

`render.yaml` describes separate Python API and Node Next.js web services using locked dependencies. Review the exact candidate before any external action. Set the API's `WEB_ORIGIN` to the exact HTTPS frontend origin and the frontend's `NEXT_PUBLIC_API_URL` to the HTTPS backend URL **before building**. Both values are manually supplied, not guessed service URLs. Rebuild Next if its public API address changes. Configure no provider keys; the public launcher creates/validates an isolated fixture database and blocks private/live routes.

The blueprint's temporary fixture DB may be regenerated after restart. It is unsuitable for durable user data. A later live anonymous service needs approved keys, policy/privacy decisions, access/abuse controls, persistent storage and verified backups. Do not turn the current development configuration into a public service.

Native Node service fields were checked against [Render's Next.js guide](https://render.com/docs/deploy-nextjs-app) and [Blueprint specification](https://render.com/docs/blueprint-spec) on 2026-12-04. Actual platform validation, provisioning, CORS/TLS, memory limits, browser rendering and account/free-plan eligibility remain unverified. No Docker or paid tooling was installed.
