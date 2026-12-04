# ADR 0006 — Observable local AI and a credential-free public candidate

- Date: 2026-11-27
- Status: Accepted for Phase 5 local implementation; publication pending separate gates

## Problem

The owner needs to inspect real AI activity, understand limits, reproduce quality checks and prepare a demonstration without exposing private keys/history. The previous knowledge screen mixed technical controls with player-facing content; administration should have an explicit internal identity.

## Decisions

1. Add a **local-only AI Lab** reading persisted generation/embedding executions, budgets and bounded Coach tool/retrieval summaries. Never invoke a model to populate it, reconstruct missing tokens, estimate charges or display private reasoning. Keep free-text questions out of this aggregate endpoint.
2. Persist evaluation run summaries only after the offline suite runner actually executes. Three distinct modes remain explicit: native-call replays, recorded-real-vector retrieval and controlled HTTP/guardrail cases. Show failed cases as failed. Results are not a general model-accuracy/jailbreak-resistance score.
3. Add a hashed anonymous browser-session reservation cap beside the existing global generation budget. It applies to every model step and persists across restarts; cache/idempotent reads do not create reservations. Sessions are not authentication and can be reset; global quotas/local route guards remain essential. Embedding calls retain their separate global budget.
4. Buffer mutating request bodies only up to a configured 32 KiB default and a 10-second body-receive deadline before application parsing. This deadline does not wrap model execution. Reject oversized/slow inputs safely with CORS, while existing schema/context/output/tool/call limits remain enforced.
5. Public mode (`APP_ENV=production`) is a **read-only fixture demonstration**, not an unauthenticated public live AI service. It rejects provider keys/live flags and requires an explicit isolated DB. Startup checks reject real profiles/private activity. Fixed demo lookup reads prepared records; private/live endpoints remain blocked even on loopback. No authentication system or distributed quota guarantee is invented.
6. Package a reviewed real Coach example from the prior authorized demo run, with exact fixed question, source-backed answer and supplied usage, clearly marked recorded. The source fixture is not a model call, chat cache hit or interactive response. It includes no private conversation history or real player identity.
7. Separate internal Lab/knowledge controls/settings in local navigation. Public UI uses fixture metrics/history, recorded Coach example and plain read-only support texts. Direct internal APIs are blocked by the backend, independently of navigation.
8. Use app factories without import-time configuration side effects. The public launcher explicitly supplies empty credentials and ignores root dotenv; the development launcher uses `uvicorn --factory`. Keep a factory alias for the old module path.
9. Prepare a source-allowlist archive with hashes, an isolated fixture DB generator, local production-mode HTTP checks and hosting/policy instructions. No source push, deployment, account creation, billing or external submission is authorized by implementation work.

## Validation and limits

Tests cover Lab provenance/privacy/filtering, actual failed evaluations, persistent session/global quotas, size boundaries, fixture-only read access and production denial of secrets/live operations. The public candidate was exercised over local HTTP, without provider calls. The full offline runner records 10 Coach, 8 retrieval and 12 guardrail cases.

Public live AI would require actual identity/authorization, coordinated quotas, policy/audience decisions and explicit approval. Browser QA, hosted tests, Riot registration resolution and optional live PostgreSQL remain separate release gates. The Lab is an internal development tool, not a player training feature.
