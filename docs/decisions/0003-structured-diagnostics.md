# ADR 0003 — Direct, evidence-referenced Gemini diagnostics

- Date: 2026-11-27
- Status: Accepted for Phase 2

## Context

The owner needs practical LLM integration experience and a useful diagnostic before chat/tool orchestration. Reliable match data and deterministic statistics already exist. Generation must remain optional, privacy-conscious, locally bounded and independently testable without credentials.

## Decisions

1. Use the official Google Gen AI SDK directly, isolated behind one narrow generation protocol. Do not add LangChain, LangGraph, agents, tools or embedding interfaces before they are used.
2. Read the model identifier and secret from backend environment configuration. The current example is `gemini-3.5-flash-lite`, checked as free-tier eligible on 2026-11-27; code has no model-name default. No billing setup is performed and the application cannot infer a project's billing tier from its key.
3. Send a bounded catalog derived from deterministic metrics, scope/groups and at most three anonymous final observations. Exclude player/profile/match identifiers, names, PUUID, rank and timestamps. Keep real identity and cache-key material local.
4. Version the instruction and output contract. Supply the Pydantic JSON Schema through the SDK, then independently validate returned text with Pydantic and reference checks. Reject unknown references/URLs and cap confidence using sample counts. These checks are not a proof of semantic correctness.
5. Make one provider request per generation. Explicitly disable the SDK's default retries and automatic function calling. On truncation, invalid output, quota failure or timeout, record safe metadata and preserve the last validated report. No fabricated example is presented as generated output.
6. Persist request reservations, actual execution metadata and validated reports in migration 0002. Budget reservations count failures conservatively. Cache identity includes the player, evidence/matches, prompt body/version, actual schema and requested model/output configuration.
7. Keep generation private/local for both demo and real inputs in this phase. Add an explicit UI action and explain de-identified third-party data use. Saved reports/statistics remain useful without a key.
8. Report only supplied tokens and measured latency. Missing usage and model version remain null. Do not estimate billing or expose private model reasoning.

## Alternatives and tradeoffs

- Free-text prompting alone requires brittle extraction and cannot serve a typed multi-section UI reliably.
- A framework would obscure the first model call and introduce orchestration before the product needs it.
- Sending the entire player history adds cost/privacy surface without helping this bounded diagnostic.
- Automatic repair loops could improve availability but also hide extra calls. One explicit call is simpler to understand and budget at this milestone.
- Confidence ceilings are intentionally simple evidence-size heuristics. Dedicated calibration/quality evaluations are future work.
- In-process serialization plus persisted reservations supports the current local worker; public multi-worker deployments need coordinated enforcement and authentication.
- A real authorized demo generation and cache hit were verified. This does not demonstrate all prompts/models/coaching quality or real-history inference.
