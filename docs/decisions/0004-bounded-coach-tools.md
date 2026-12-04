# ADR 0004 — Bounded post-game coach with native function calls

- Date: 2026-11-27
- Status: Accepted for Phase 3

## Problem and resulting behavior

Players need to ask follow-up questions about saved match data. A fixed diagnostic cannot choose a different query for every question. The coach now persists conversations, lets Gemini request specific read-only computations, validates those requests in Python, and presents actual executions with its answer.

## Decisions

1. Continue using the official SDK, with a separate `CoachGenerationProvider.step` protocol beside Phase 2's single-call protocol. No orchestration framework or external tools are needed for this small loop.
2. Declare four data functions: `get_performance_summary`, `get_composition_groups`, `compare_periods`, `get_match_snapshot`. Dispatch through a fixed registry, validate arguments with Pydantic (`extra=forbid`, strict bounded integers), and return bounded JSON. No player IDs, SQL, commands, arbitrary functions or URLs are accepted as arguments.
3. Bind profile and filters on conversation creation. Pin the effective set when data exists. Each turn loads one consistent dashboard snapshot, used by every tool in that turn. Later turns may see newly synchronized matches within those filters. Old answers retain their original tool results.
4. Use `finish_coaching` as a terminal native function with a strict answer schema. It must be the only call in that response. Validate evidence references against successful queries from the current turn, require references for `grounded`, and reject URLs. Do not present arbitrary model text or reasoning as the final answer.
5. Defaults: at most 3 model calls, 4 data queries, 2,048 output tokens per call, 24,000 serialized input characters per call, 120 seconds per turn, 3 seconds per tool wait, 4 prior successful turns in context, 30 saved turns per conversation, and 50 conversations per player. Character limits are not token estimates. A timed-out worker thread may finish its bounded read-only computation.
6. Force only `finish_coaching` on the last allowed model call or after the tool budget is used. Backend checks enforce limits even if the model ignores its requested function names. No automatic retries, repairs or tool dispatch by the SDK.
7. Share the existing persistent rolling 24-hour call budget and a single in-process inference lock with diagnostics. Reserve every model step before sending it. Only internal continuations skip the inter-turn minimum interval; they still respect daily and provider cooldown limits. Failed attempts count conservatively. This remains single-worker local development.
8. Persist conversations and turns in migration 0003. Turns contain user text, validated answer, sanitized tool arguments/results, usage/execution metadata, and memory inclusion counts. Use a caller UUID for idempotent sends; the same ID with different text is a conflict. Failed/unknown network outcomes do not trigger an automatic new inference. Recover interrupted turns at startup without replaying them.
9. All conversation reads and writes are private/local, including demo conversations, because free text may be private. Existing Riot access guards still apply. Automatic match context excludes identity, timestamps, rank and IDs. **User text and selected conversation memory are sent verbatim** and may contain information the user typed: disclose this distinction and Google's unpaid-service terms.
10. Retain complete native model content and opaque thought signatures only in RAM inside one turn for valid subsequent function responses. Send results with `role=user` on generateContent. Never store/display private thought text or signatures. Missing usage is null, and no financial charge is estimated.

## Validation and limits

Credential-free tests exercise the loop, actual deterministic tools, allowlist failures, missing data, unknown evidence, repeated sends, shared quotas, bounded history, timeouts and persistence across app restarts. A mock transport checks the installed official SDK's wire contract, function IDs and signature preservation. `scripts/eval_coach.py` runs 10 named replay scenarios against actual backend tools; it checks orchestration, not a real model's tool selection or language quality.

Live validation used only fictional demo data. The first attempt exposed an incorrect tool-result role, fixed to `user` and covered by a transport test. Successful real responses called actual tools and cited matching metrics. Manual review also found exercises requesting unavailable round data/costs; prompt versions 1.0.1/1.0.2 explicitly constrain exercises to visible final observations. Version 1.0.2 has offline coverage but was not live-generated after the local budget reached its limit. Schema/reference checks do not prove semantic correctness or complete injection resistance.

## Alternatives

- Sending the entire history every time spends more context and removes observable query selection.
- SDK automatic function calling hides dispatch and makes budgets less inspectable.
- Plain-text answers would simplify the protocol but weaken evidence linkage and typed presentation.
- LangGraph would add state machinery before the current linear loop needs it. Reconsider for branches, durable resumptions or human approvals.
- RAG and patch/meta lookup need authorized knowledge and retrieval evaluation; they remain Phase 4.
