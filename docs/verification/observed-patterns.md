# Observed final-board foundation verification

Date: 2026-12-07. Local Windows/SQLite. No publication or remote push.

## Actual results

- API: `.venv/Scripts/python.exe -m pytest apps/api -q --tb=short` — **277 passed, 2 skipped**. Skips require an actual PostgreSQL test server. Twenty-four new cases cover independent outcome denominators, privacy, transaction rollback, immutable old snapshots, retention, source/set/patch/queue isolation, scope injection, empty corpus grounding, real-adapter transport and native replay.
- Ruff lint and format check passed for API/scripts; strict mypy passed for **91 app files**.
- Web: **51 tests passed**, including sample switching, rates/denominators, duplicate items, empty corpus, public-mode private-request avoidance and old match contracts. ESLint, TypeScript, Prettier and production build passed.
- Existing offline evaluation: **55/55** cases passed (18 Coach/window, 25 retrieval, 12 guardrails). These use replay/local fixtures, not real-model semantic scoring. They did not write evaluation activity to the real application database.
- `scripts/build_game_reference.py --check-sources` matched committed metadata to the explicitly captured official JSON. Default invocation also validates the committed bundle offline without needing ignored raw captures. Source URLs and hashes are included in the bundle. The new Set 19 unlock export was retrieved from the official fixed reviewed Data Dragon URL without any player/key parameter.
- Actual local HTTP smoke passed for pages/static assets, API/CORS/request IDs, fictional demo persistence/metrics/detail, saved diagnosis/chat state and curated index status. It made no model/embedding or Riot request.

## Real private Riot acquisition

The existing enabled private key and previously authorized profile were used for one bounded ten-game sync through the running local HTTP API. Readiness returned schema `0007`. Sync returned HTTP 200, one new personal match and 51 total matches for that profile.

Ten complete lobbies were captured, containing **80 final boards**. The ranked filter independently returned **9 games / 72 board outcomes**; one normal game remains in its own queue scope. Corpus level statistics returned HTTP 200. Rank history returned HTTP 200 with **zero observations**: no usable optional ranked entry was obtained, and no snapshot or historical LP was invented. No specific upstream reason is inferred.

The sanitized local check summary is `.artifacts/reviews/observed-patterns-live.json` (ignored). It contains statuses/counts, not player identity, credentials or game contents. No personal prompt, match data or opponent data was sent to Gemini; actual execution count stayed 77.

## Backup and preservation

A reviewed SQLite backup was created before the first schema change at `.artifacts/backups/observed-patterns-before-20261207.db`, with manifest/checksum. After real sync, all original rows were compared by their actual primary keys and every column against the backup:

| Data | Original rows preserved | Current rows after sync |
| --- | ---: | ---: |
| Personal match snapshots | 140 | 141 |
| Conversation turns | 31 | 31 |
| AI executions | 77 | 77 |
| Saved analyses | 7 | 7 |
| Knowledge chunks | 21 | 21 |

All ten actual lobby payloads matched their stored canonical SHA-256 and excluded opponent identity keys. Lobby records contain source-game deduplication hashes, game metadata and final placement/board observations, not irreversible anonymity guarantees. Personal identifiers remain in the existing private player store. Captured raw lobby rows expire; aggregates already included in private conversation traces follow conversation retention.

## Limits

Browser runtime initialized, but URL selection reported no browser and documented discovery returned an empty browser list. No visual, keyboard, responsive or browser interaction pass is claimed. Component tests and HTTP checks are distinct evidence.

PostgreSQL DDL compiles in core tests; no live PostgreSQL/pgvector run occurred. Coach `3.3.0` and diagnostic `2.1.0` have deterministic/replay validation only, without a new live Gemini generation or controlled answer-quality benchmark. The prior `3.2.0` demo result remains historical.

The new data describes a small, biased local observational sample. Numeric patch prefixes are not independent hotfix verification. Existing unknown-version personal snapshots remain unchanged, and extra terminal fields on those selected snapshots are not backfilled. New lobby captures can contain those fields separately. No round timing, rerolls, positioning, chosen augments, causal mistakes, complete named archetypes, population rankings or statistical sufficiency is claimed.
