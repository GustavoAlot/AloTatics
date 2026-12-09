# Recorded portfolio preview

This candidate uses a reviewed frozen copy of real data. It does not publish or
modify the development database, call Riot/Gemini, accept new conversations or
collect visitor questions. Hosting and Git publication have not been performed.

## Review the prepared candidate

From the repository root in PowerShell, with the repository dependencies installed:

```powershell
.\.venv\Scripts\python.exe scripts/preview_portfolio.py
```

Open **http://localhost:3001**. The script builds a separate production frontend,
starts the read-only API on 8001 and supervises both processes. Stop it with Ctrl+C
or type `q` and press Enter in that terminal. Existing services on 3000/8000 are
left alone. Occupied preview ports are refused rather than terminated.

The default artifact directory is `.artifacts/portfolio/current`. Another reviewed
directory can be selected with `--directory`; `--api-port` and `--web-port` choose
different local ports without editing either `.env` file. The preview API always
ignores root dotenv and does not construct provider clients.

For an automated build/HTTP/start/stop check:

```powershell
.\.venv\Scripts\python.exe scripts/preview_portfolio.py --check
```

## What to review

- Overview explains the portfolio's scope, source sample/date and limitations.
  Personal metrics and aggregate high-elo statistics are separate. Explore
  champion/core/item/build/trait groups and a champion filter such as `Ahri`.
- History filters and individual match details use the published real profile.
  Search selects published profiles; it cannot import arbitrary accounts.
- Coach provides two selected conversation excerpts. Answers keep their original
  text/date; omitted failures stay in the private source. There is no live composer.
- Insights shows the last valid recorded report and its original sample/date. Its
  fixed scope does not follow history filters, and its historical reference can
  differ from the published sample. A failed attempted refresh is not relabeled as
  a new report.
- Privacy describes the selected real data, anonymized aggregates, recorded
  excerpts, image delivery and absence of new provider requests in this candidate.

## Explicit data preparation

Only run collection against the private local application with a valid local key.
The existing collector's configured ceilings, pacing, deduplication, request budget
and publication rules remain in effect. A rejected key/failed job preserves the
previous published reference. The portfolio never resumes collection on startup.

After collection is complete, take a verified backup following
[operations](operations.md), select the authorized profile and one or two saved
conversation IDs, then export to a **new** directory:

```powershell
.\.venv\Scripts\python.exe scripts/export_portfolio.py --output .artifacts/portfolio/review-next --player PLAYER_ID --conversation FIRST_CONVERSATION_ID --conversation SECOND_CONVERSATION_ID --set 19
```

The exporter reads the local configured database in read-only mode. It refuses an
existing destination. Failed/partial exports lack a valid manifest and cannot be
served; retain them for investigation and select a new path rather than overwriting.

`portfolio.json` is a strict public display projection; `reference.sqlite` contains
only `meta_snapshots` and `meta_stat_groups`. `manifest.json` records checksums and
actual counts. Inspect the texts and original dates before choosing an artifact for
publication. The original private records, failure history and execution metadata
are preserved; no database migration is needed for this snapshot runtime.

## Later deployment

The stateless API can run with:

```powershell
.\.venv\Scripts\python.exe scripts/serve_portfolio.py --directory .artifacts/portfolio/current --port 8001
```

Actual hosting requires explicit HTTPS frontend origins, a frontend build with its
public API URL and an approved way to distribute the reviewed artifact. The current
uncompressed reference is approximately 269 MiB, excluded from Git; a compressed
release artifact/object store or a smaller reviewed export is a later packaging
decision. Do not commit `.env`, the private DB or backups. Riot registration/policy
review and owner publication approval remain pending. Live inference would require
a separate access/privacy/audience and abuse-control implementation.
