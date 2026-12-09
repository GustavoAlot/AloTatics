# Controlled Gemini checks — 2026-12-07

## Outcome

No permanent fix or deterministic backend cause was established. Google returned actual HTTP 503 `UNAVAILABLE` responses, with a finite logged category of `capacity` in the new checks. Some requests with the original diagnostic schema succeeded, while others failed. The final normal diagnostic route, including retrieval, **still failed with 503**. A successful connectivity experiment is not a published diagnosis or proof of normal Coach availability.

The owner authorized increasing only the local session cap from 20 to 30 for these experiments, keeping the global cap at 100. Exactly ten additional reservations were used in the existing technical session; no new-session workaround, quota refund, automatic retry, key/model change or billing activation occurred. The original configuration was restored (the session variable was originally absent, so its default is again 20). A read-only HTTP check confirmed 30 retained technical-session reservations against the restored 20 cap and 49/100 global reservations. Browser sessions have independent session counts and share that global cap.

## Method and actual results

All real requests used the configured `gemini-3.5-flash-lite`, owned minimal text or fictional Set 13 ranked demo data. Personal conversation/history was inspected locally only and never replayed to Google. Each SDK call used one HTTP attempt, with retries disabled. The existing shared inference lock, persistent session/global reservations, timeout and provider cooldown applied to every test. Tests were explicitly initiated, never run by health/startup or Lab reads.

The first three checks preceded the temporary increase. Their minimal checks used a different SDK adapter instance from diagnostics. The operational check now shares the diagnostic adapter/client within each API process. Development reloads occurred between experiment groups; this is a small sequential investigation, not a randomized, single-process benchmark.

| Check | Context characters | Output cap | HTTP | Measured latency | Supplied total tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial minimal plain text | 30 | 64 | 200 | 1,319 ms | 9 |
| Initial normal diagnosis, retrieval included | 8,920 | 8,192 | 503 | 3,100 ms | unknown |
| Initial one-field JSON | 30 | 64 | 200 | 2,443 ms | 14 |
| Same tiny JSON with diagnostic SDK controls | 30 | 64 | 200 | 5,581 ms | 19 |
| Same tiny JSON, larger output cap | 30 | 8,192 | 503 | 8,054 ms | unknown |
| Full demo context, one-field JSON schema | 8,424 | 8,192 | 200 | 9,136 ms | 4,014 |
| Full demo context, original diagnosis schema | 8,424 | 8,192 | 503 | 1,917 ms | unknown |
| Same diagnosis, smaller output cap | 8,424 | 4,096 | 503 | 5,189 ms | unknown |
| Reduced evidence, original diagnosis schema | 2,347 | 8,192 | 503 | 5,810 ms | unknown |
| Full context, diagnosis schema with local references expanded | 8,424 | 8,192 | 200 | 10,928 ms | 4,683 |
| Repeated expanded-schema check | 8,424 | 8,192 | 200 | 12,023 ms | 4,651 |
| Repeated **original** schema, unchanged request hashes | 8,424 | 8,192 | 200 | 11,251 ms | 4,579 |
| Final normal diagnosis, retrieval included | 8,920 | 8,192 | 503 | 1,822 ms | unknown |

The named diagnosis experiments deliberately omit RAG/embedding calls. They use the real context builder, fixed fictional actor/filters and existing system instruction. Reduced evidence retains the exercise catalog and four sample/metric records. Status-only checks test delivery, not diagnostic compliance. Expanded schemas preserve the fixed acyclic schema's constraints; this is an experiment only. Normal generation still uses the original schema and unchanged output limits. Successful full-schema checks validate Pydantic shape, not evidence relevance or strategic correctness, and do not publish model output as a report.

These observations do not prove that the output cap, local references, input size or retrieval causes 503. In particular, the unchanged original schema later succeeded. Both normal-route checks failed, so normal post-retrieval operation was not validated successfully here. Independent repetitions at another time or a separately authorized model comparison remain necessary to isolate upstream capacity from request-specific behavior. The Google project's actual quota/billing tier was not inferred from local counts.

Metadata-only real records and their index are ignored local files under `.artifacts/reviews/provider-*-20261207*.json`. No raw provider error text, secret, personal prompt or private reasoning is committed. Failed attempts remain counted and the last valid diagnosis remains available.

## Implemented operation and verification

`POST /api/internal/provider-check` accepts only named server-owned modes. It takes no arbitrary text, schema, model, URL, player or conversation. It uses local/private guards and rejects public production. `ProviderCheck` orchestrates fixed inputs through a provider port; generation stays independent of diagnostics. The Lab remains GET-only metadata reading. Input hashes, case/configuration, actual usage, latency and status are persisted under `provider-connectivity-check` version `1.2.0`.

The SDK logs only allowlisted upstream status and finite categories (`capacity`, `generation_preempted`, `provider_internal`, `unspecified`). Original exception messages remain transient. The distinction between local quota, Google 429, transport failure, invalid output and Google 503 is preserved.

Credential-free validation: **306 API tests passed, two optional PostgreSQL skips**; Ruff lint/format and strict mypy (93 app files) passed. **56/56 offline cases** passed (19 Coach/window, 25 retrieval, 12 guardrails). Coverage includes the actual SDK HTTP boundary, one attempt, safe logs, injected-provider controls, persistent quotas/cooldowns, fixed experiment inputs, request correlation, remote/origin denial and obsolete Lab POST rejection. No frontend code changed or new frontend/browser/PostgreSQL/hosting pass is claimed.

Official references reviewed: [Google retry/error guidance](https://aistudio.google.com/docs/troubleshooting#retry-strategy), [Google explanation of 429 versus 503](https://discuss.ai.google.dev/t/handling-429-503-errors-from-the-gemini-api/124640) and [structured-output contracts and limits](https://aistudio.google.com/docs/structured-output). These explain the API contract; they do not identify the precise cause of our individual failed requests.
