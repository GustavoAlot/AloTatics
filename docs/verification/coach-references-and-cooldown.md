# Coach reference failures and cooldown feedback — 2026-12-05

## Reported behavior and evidence

The owner reported a rejected written answer and a diagnostic-specific wait message when using a suggested chat question. Private saved turns confirmed two `coach_invalid_evidence` failures after successful data tools. One contained an empty knowledge result; the other used only performance and final-match tools. Invalid terminal arguments were not persisted, so the exact failed branch of those historical responses cannot be reconstructed. No historical answer or rejection reason was invented.

The following failed turn had `ai_cooldown`, no tool/model executions and the shared generation repository's message “Aguarde antes de gerar outro diagnóstico.” The interval applies to both Coach and Insights, including failed model attempts. It was not a broken suggestion button or evidence of a provider outage. The protection remains enabled.

## Corrections

- Rebuild the native terminal schema at every model step using only successful current-turn references. Exclude empty knowledge results, offer only actually retrieved passage IDs and advertise an empty array when none exist. Distinguish `tool.N` evidence IDs from `hits[].id` source IDs in the schema and Coach prompt `3.1.0`.
- Preserve independent backend rejection of fabricated/failed/empty references, model-provided URLs, unknown passages and a real passage whose retrieval is absent from `evidence_ids`. No guessed ID substitution, acceptance of invalid answers or automatic model repair/retry.
- Hash the actual context and actual native declarations separately for every reserved model step, and count their actual serialized character size. Preserve snapshot scope, private input lineage and existing call/context/tool bounds.
- Log only a server-owned rejection category in the correlated `coach_evidence_rejected` event. Questions, invalid answer text, model reasoning and supplied invalid IDs are not logged. Historical generic failures stay historical.
- Use a workflow-neutral interval message. Save an optional absolute UTC `retry_at` on the turn for provider Retry-After and the remaining local interval, including a completed turn with recent model reservations. Persist the later deadline; do not reset or refund reservations.
- Show a countdown, preserve a failed question for editing and disable sending while waiting. Reopening a conversation uses the stored deadline rather than restarting the timer. A new deliberate submission gets a new UUID; an unknown HTTP outcome continues to verify the original UUID only after its Retry-After. Countdown expiry never automatically sends a question.

The stored/read contract defaults `retry_at` to null for old turns. No database migration, new endpoint, dependency, quota change or public capability was required. The player still sees normal chat controls, not internal reference choices or execution traces.

## Actual verification

| Check | Result |
| --- | --- |
| Full backend pytest | 227 passed; two optional PostgreSQL tests skipped |
| Frontend Vitest | 45 passed |
| Ruff / format / strict mypy | Passed; 86 application files typed |
| ESLint / TypeScript / Prettier | Passed |
| Next.js production build | Passed |
| Offline evaluations | 47/47; same recorded/controlled coverage, not a model-quality score |
| Local API/web HTTP smoke | Passed; no inference or embedding request |

Five added backend regressions verify step-specific native reference choices and context/schema lineage, empty retrieval exclusion versus independent rejection, private rejection-log redaction and persisted cooldown/idempotency without a new model attempt. The existing actual retrieval integration additionally checks native passage choices and rejects cross-tool citation misuse. Three frontend flows verify draft preservation/countdown/manual resubmission, deadline preservation on reload and same-UUID HTTP verification after Retry-After.

One separate real fictional-demo check ran with `gemini-3.5-flash-lite` and prompt `3.1.0`. Google accepted the native declarations and completed performance and knowledge tool steps. The two steps measured 1,972 ms and 3,772 ms, with supplied usage 3,005 input / 12 output / 3,017 total and 3,368 input / 23 output / 3,391 total tokens. Thinking counts were absent. The demo test session had two remaining calls and reached its 20-call rolling limit before a third final step; the saved turn correctly reports `ai_session_budget`. **This does not establish successful real final-answer validation for the new prompt.** No new session, quota increase, refund or retry was used to bypass the limit. Personal player data was not sent.

The corrected API contract was confirmed active on the running server. The owner then retried in the browser and reported Gemini unavailable. The actual saved turn and correlated logs show two successful `3.1.0` steps (performance summary and final-match snapshot), followed by a Google HTTP 503 on the final model step at 16:13:26 UTC. This is recorded as `ai_provider_unavailable`, not as successful final validation or as a new evidence rejection. The exact upstream cause is unknown; no global outage or invalid-key diagnosis is claimed. Google's [troubleshooting guide](https://aistudio.google.com/docs/troubleshooting#retry-strategy) classifies 503 as a transient condition for which a later retry can be appropriate. The project's no-hidden-retries policy remains unchanged; the owner can deliberately resend after the displayed interval. Old failed turns and idempotent sends remain saved.

A successful real final answer with this new prompt, a broader real answer set, browser visual/E2E verification, live PostgreSQL and hosted behavior remain separate checks.
