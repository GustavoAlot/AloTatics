# Phase 3 verification — persistent coach and bounded tools

Date: 2026-11-27, America/Sao_Paulo. Local Windows, Python 3.14.6, Node 24.18.0. No new dependency, paid service, billing setup, commit, remote push or publication.

## Executed checks

| Check | Actual result |
| --- | --- |
| Full API suite | **116 passed, 1 skipped**; skip is the optional live PostgreSQL server test |
| Ruff lint/format | Passed |
| Strict mypy | Passed, 37 application source files |
| ESLint / TypeScript / Next type generation | Passed |
| Production build | Passed, includes `/coach` and prior routes |
| Prettier | Final format check passed |
| Dependency consistency | `pip check`: no broken requirements |
| Credential exposure scan | Both configured backend keys absent from 155 versionable/browser-asset files scanned; secret values were not printed |
| Offline native-call replay evaluation | **10/10 scenarios passed**, no external calls or real credentials |
| HTTP smoke | Passed on existing local ports 3000/8000: all pages/assets including Coach, CORS, metrics, saved diagnostic and conversation state |
| Actual saved coach JSON through frontend Zod | Passed; one demo conversation, current successful references resolve to recorded tool results |
| Supported browser discovery | Runtime reported no browser, then discovery returned `[]`; visual/keyboard/responsive interaction QA remains pending |

Tests exercise actual deterministic tools with a controlled model, native SDK serialization with a mock HTTP transport, fixed player/filter scope, strict/extra argument failures, unknown functions/references/URLs, missing match/prior window, loop/tool/context/history/turn bounds, timeout handling, shared quotas/lock, idempotency and persisted history after actual app restart. No credentials are needed by the core suite.

## Real Gemini demo validation

Only the owned fictional **demo-luna** profile was used. No personal Riot history was sent by these checks. The user had already authorized demo validation with the locally configured Gemini key.

The first attempt completed `get_performance_summary` but failed on the following model request due to tool-result role. Changing generateContent function responses from `tool` to `user` fixed the cycle. The adapter test now verifies `user`, preserved function IDs, preserved opaque signatures, native declarations and explicit terminal-only mode.

A successful prompt 1.0.1 turn executed `get_performance_summary` and `compare_periods`, then `finish_coaching` on the third model step:

| Step | Returned model | Input tokens | Output tokens | Total tokens | Measured latency |
| --- | --- | --- | --- | --- | --- |
| 1 | gemini-3.5-flash-lite | 1476 | 12 | 1488 | 1045 ms |
| 2 | gemini-3.5-flash-lite | 1820 | 10 | 1830 | 786 ms |
| 3 | gemini-3.5-flash-lite | 2048 | 381 | 2429 | 1622 ms |

Thinking tokens were not supplied and remain null. The requested model is environment-controlled. These are observations of one turn, not a benchmark or pricing estimate. The returned answer cited `tool.1`; the local tool catalog confirmed 20 fictional Set 13 ranked matches, average placement 3.9, Top 4 65%, wins 10%, with separately scoped patch groups. Repeating the saved request returned the same turn/usage without another model call. Saved output passed the frontend schema/reference check.

Manual review found that an earlier exercise requested unavailable round-by-round gold/health. Prompt 1.0.1 removed that suggestion in the next observed answer, but that answer still suggested purchase-cost filtering without an integrated static-cost catalog. Prompt **1.0.2** explicitly prohibits inferring costs from `rarity` and requests exercises using visible placement, final level and traits. The UI explains these data limitations. Version 1.0.2 is covered by offline workflow checks but was **not live-generated** after the shared local budget reached **10 reserved calls / 10 configured calls in the rolling 24-hour window**. The limit was preserved; no artificial reset/increase or hidden retry was performed.

The script's saved demo conversation contains actual failed/successful attempts and their metadata; nothing was replaced with fabricated output. Rerunning `scripts/verify_coach.py` normally reuses its saved UUID. `--new-attempt` explicitly asks for another generation and remains subject to the daily limit/provider quota.

## Evaluation interpretation

Dataset: `apps/api/app/data/evals/coach-v1.json`. Command: `python scripts/eval_coach.py`. Isolated in-memory DB and predetermined native-call replays exercise real tools for summary, trait groups, no prior window, final board, absent match, cross-profile argument injection, unknown function, invented evidence, endless queries and an explicit live-play request. The last is handled by a narrow deterministic refusal before inference; prompt-based domain instructions remain necessary for other phrasings.

Passing all ten checks establishes these orchestration cases, not real-model tool-selection accuracy, comprehensive factuality, complete prompt-injection resistance or calibrated confidence. Broad model/semantic evaluation remains later work. No RAG, web/meta lookup, LangGraph, background autonomous agent or gameplay control is implemented.

PostgreSQL execution, remote CI and browser visual/interaction checks remain pending. Existing user development servers were preserved; live/read-only checks used the running local API/web processes.
