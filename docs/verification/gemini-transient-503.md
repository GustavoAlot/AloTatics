# Gemini transient HTTP 503 — 2026-12-07

The owner's latest saved Coach `3.3.0` turn failed after a successful initial model call. The initial request was accepted, returned the configured actual model and supplied usage; the next request received HTTP 503 from Google after 917 ms. Correlated allowlisted logs record `gemini_api_failure` with `http_status=503`. No successful final answer or token counts were invented for that failed attempt. This is evidence of that upstream failure, not evidence of a global outage or a precise overload cause.

The adapter now keeps `ai_provider_unavailable` but displays an explicit temporary HTTP 503 message. It passes the provider's Retry-After to the existing execution cooldown; absent or invalid headers use the existing parser's 30-second fallback. The saved turn's retry deadline drives the existing manual countdown. SDK retries remain disabled, reservations remain counted and no automatic request replay, model/key change or quota reset is introduced.

One real check used only the already authorized fictional demo and a new independently authored question about observed builds. It used the usual local session and existing budgets, without sending personal conversation/history or Riot queries. `get_observed_patterns` succeeded; two model steps completed with actual model `gemini-3.5-flash-lite`:

| Step | Measured latency | Input tokens | Output tokens | Total tokens |
| --- | ---: | ---: | ---: | ---: |
| Initial tool selection | 1,414 ms | 3,340 | 27 | 3,367 |
| Final answer | 7,994 ms | 4,496 | 434 | 4,930 |

The final turn was saved successfully. The ignored demo-only record is `.artifacts/reviews/gemini-503-demo-20261207.json`. That success confirms the concrete request completed and the new pattern tool worked with the real provider; it does not guarantee future availability or establish general semantic coaching quality. Historical failures stay in the chat and execution store.

Credential-free tests cover a supplied delay, absent/invalid delays, sanitized error text, exactly one SDK request, a saved deadline and a second blocked send without another model step. The full API suite passed **281 tests**, with two optional live PostgreSQL skips; targeted SDK/reference tests passed 19 cases. Ruff lint/format and strict mypy pass. No frontend code, migrations, dependencies or authorization changes are required for this follow-up.

Google documents 503 as temporary service unavailability and recommends waiting before retrying: [official troubleshooting](https://aistudio.google.com/docs/troubleshooting#retry-strategy). This implementation keeps retries explicit and conservatively accounted rather than enabling untracked SDK retries.
