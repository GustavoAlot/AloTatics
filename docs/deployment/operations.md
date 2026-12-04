# Runtime, audit and recovery

This runbook describes implemented local operations and the review-only demo candidate. No hosting account, remote repository, paid service or public live inference is configured by these commands.

## Start and health

From the repository root in two PowerShell terminals:

```powershell
.\.venv\Scripts\python.exe scripts/dev_api.py
npm.cmd run dev
```

Open `http://localhost:3000`. The API is on `http://localhost:8000`; `/health` is process liveness and `/health/ready` verifies DB reachability and schema revision `0006`. Readiness never calls Riot or Gemini. The launcher refuses an occupied port. Startup also refuses another API holding the same database, even on another port.

The supported topology is one API worker and one Next.js process. Uvicorn reload is for development only. Do not add workers/replicas or delete `.server.lock` to bypass an active process. OS/advisory ownership is released when its connection/process exits; the SQLite lock file can safely remain on disk. PostgreSQL ownership requires a direct connection or session-pooling mode, not transaction pooling.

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

## Review-only deployment

`render.yaml` describes separate Python API and Node Next.js web services using locked dependencies. Review the exact candidate before any external action. Set the API's `WEB_ORIGIN` to the exact HTTPS frontend origin and the frontend's `NEXT_PUBLIC_API_URL` to the HTTPS backend URL **before building**. Both values are manually supplied, not guessed service URLs. Rebuild Next if its public API address changes. Configure no provider keys; the public launcher creates/validates an isolated fixture database and blocks private/live routes.

The blueprint's temporary fixture DB may be regenerated after restart. It is unsuitable for durable user data. A later live anonymous service needs approved keys, policy/privacy decisions, access/abuse controls, persistent storage and verified backups. Do not turn the current development configuration into a public service.

Native Node service fields were checked against [Render's Next.js guide](https://render.com/docs/deploy-nextjs-app) and [Blueprint specification](https://render.com/docs/blueprint-spec) on 2026-12-04. Actual platform validation, provisioning, CORS/TLS, memory limits, browser rendering and account/free-plan eligibility remain unverified. No Docker or paid tooling was installed.
