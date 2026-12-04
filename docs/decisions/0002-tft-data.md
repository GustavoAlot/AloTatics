# ADR 0002 — Reliable TFT snapshots before AI

- Date: 2026-11-27
- Status: Accepted for Phase 1

## Context

The product needs useful real/demo data before generative interpretation. The owner has a temporary Riot key for private development. Docker is unavailable, so requiring a local PostgreSQL server would prevent a credential-free runnable demo in this workspace.

## Decisions

1. Keep the planned PostgreSQL/SQLAlchemy/Alembic target and provide SQLite as the local default, using the same typed models and portable migration. This is a local execution option, not a replacement of the hosted database plan. PostgreSQL-specific behavior still needs its real integration test.
2. Use an explicit async `MatchDataProvider` protocol for Riot and owned demo fixtures. Persist a normalized selected-player snapshot rather than a raw entire-lobby response.
3. Store only two currently used entities: player identity/sync metadata and player match snapshots. Use a composite key to prevent duplicate snapshots. Keep flexible board details in validated JSON; no premature JSONB analytics or pgvector.
4. Perform deterministic filtering/metrics in Python. Show exact sample sizes, null empty statistics and explicit evidence limits. Dominant-trait groups must include set/patch/queue in the key and must not be labeled a complete composition classification.
5. Synchronize at most 50 recent IDs. Fetch missing details only and commit a complete validated batch atomically. Cache equal/smaller sync windows briefly; never silently fall back to demonstration records.
6. Use HTTPX2, already the supported test transport, as the isolated async runtime transport. Keep hosts fixed; use regional routing for account/matches and platform routing for verified league lookup.
7. Keep connected mode in one local worker, enabled by backend configuration plus loopback/Host/origin guards. Reject it in production. Authentication/quotas for public use are future work, not bypassed by CORS.
8. Use immediate explicit 429 responses with a shared Retry-After cooldown instead of potentially minutes-long automatic retries. Transient transport/5xx failures use bounded backoff/jitter. Conservatively pause a full saturated header window when the actual reset time is not known.
9. Add Zod because the data boundary is now much larger than a health response. TypeScript types alone cannot validate runtime JSON; actual demo and saved Riot responses must parse through the frontend schemas.
10. Preserve game identifiers and use original UI visuals rather than guessing localized names or asset paths. Official Data Dragon documents an upcoming pipeline change; asset enrichment deserves a separate verified integration.

## Consequences and tradeoffs

- The demo and private Riot workflows run on this Windows machine without Docker or paid infrastructure.
- Real Riot history and optional rank were validated with a locally configured temporary key; no key or raw private snapshot is committed.
- Complete-batch atomicity can require downloading uncommitted details again after a failure. This is acceptable for the current 50-match bound and avoids reporting incomplete imports as successful.
- The snapshot table duplicates shared match metadata across selected participants. This deliberate small-model tradeoff can be revisited if multi-player analytics makes it useful.
- In-process locks/cooldowns are not distributed. Additional API workers or public hosting require coordinated consumption controls and authorization.
- SQLite tests, PostgreSQL DDL compilation and a configured PostgreSQL CI test are not equivalent to a successful live PostgreSQL run. This remains explicit in the verification record.
- Browser rendering/interaction QA is still pending because no supported browser was available. HTTP/build/schema checks do not substitute for it.
