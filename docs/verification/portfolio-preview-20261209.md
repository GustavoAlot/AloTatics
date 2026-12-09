# Recorded portfolio verification — 2026-12-09

## Actual data preparation

An explicit new Set 19 collection was queued with the existing ceilings of 1,000
games, 50 seeds, 2,000 requests, three history pages and a seven-day lookback.
The sandboxed attempt timed out. A network-enabled resume received
`riot_key_rejected`; a subsequent owner-supplied key was saved only in ignored
`.env`, verified as the worker's actual setting, and was also rejected. No new
games were acquired. The run remains paused; no worker was left serving.

An explicitly requested diagnostic refresh for FOUR vakio#br1, 20 ranked Set 19
matches, failed with `ai_invalid_evidence`. No report was published. The selected
valid existing report retains **2026-12-05T15:52:45.492008Z** and its 30-match
original scope. This check consumed an actual normal generation attempt; it was
not silently retried or represented as a successful refresh.

The isolated prepared candidate contains:

| Public material | Actual count |
| --- | ---: |
| Published reference games | 556 |
| Anonymous final boards represented by aggregates | 4,448 |
| Actual materialized group/window rows | 175,054 |
| Selected profile's saved matches | 69 |
| Recorded conversation excerpts | 2 |
| Included saved model answers | 7 |
| Omitted failed/insufficient/recovery turns | 11 |

The reference is the previously published Set 19 BR sample; its unknown patch and
original game/computation dates are preserved. The 69 personal matches retain
their actual sets/queues and are filtered by the existing dashboard calculation.
Private DB backup: `.artifacts/backups/before-portfolio-20261209.db`, with the backup
tool's successful integrity/foreign-key/schema manifest. Selected source
conversations and all their errors remain untouched.

Artifacts are ignored under `.artifacts/portfolio/current`; the reference file is
269.1 MiB. Both hashes, counts, strict public contracts and the two-table allowlist
were verified by the real portfolio loader. Published source IDs and match IDs are
replaced by dedicated public identifiers. Public text is an authorized excerpt,
not an automatic full-history dump or a statement of model accuracy.

## Executed validation

- Final full API regression: **460 passed, 3 optional PostgreSQL tests skipped**.
  This includes seven focused snapshot/launcher tests, including rejection of
  unreviewed nested aggregate fields.
- Web regression: **64 passed**; ESLint and TypeScript passed. Production build
  produced all ten existing routes with the isolated portfolio API URL.
- Final Ruff lint/format and strict mypy passed (123 application files).
- Real loopback HTTP: readiness/config, profile dashboard, an actual selected match,
  both recorded conversations, the saved Insight, all five exposed reference views
  and overview/history/Coach/Insights/privacy returned 200.
- Those five actual reference reads returned eight groups from 556 games, taking
  **6–15 ms** in this local sequential HTTP check. These are measured request
  timings, not a concurrency/load or hosted-performance benchmark.
- Lab, knowledge administration and collection were absent (404). Owned tests also
  reject generation/sync posts, invalid filters, a different player's identifier,
  tampered manifests and reference DBs containing extra private tables. Attempts
  to write through the public reference connection fail as read-only.
- A committed-WAL fixture verifies that the private read-only exporter does not
  miss recent committed records by incorrectly using SQLite immutable mode.
- Terminating the verified temporary web child caused the preview supervisor to
  shut down its API. `--check` exited successfully after build/HTTP checks. A final
  ordinary preview also exited successfully through actual `q` + Enter input,
  shutting down its API; no unrelated Python/Node processes or development servers
  were terminated. Ports 3001/8001 were released while 3000/8000 stayed available.
- The final served frontend's 13 JS script assets were read over HTTP: its public
  API URL points to 8001 and no Riot credential prefix was present. The standard
  `/health` contract returned `ok` independently of snapshot readiness.

The HTTP result file is `.artifacts/validation/portfolio-http-20261209.json`.
Browser discovery and bootstrap troubleshooting returned no available browser;
no visual/E2E pass is claimed. No deployment, remote push or commit was performed.
No successful fresh collection or fresh real diagnostic is claimed.
