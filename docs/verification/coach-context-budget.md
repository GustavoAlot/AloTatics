# Coach request context versus daily quota — 2026-12-07

The latest owner conversation ended with `coach_context_limit` after two successful model steps and successful `get_recent_matches(5)` / `search_knowledge` tools. Local read-only inspection found 9 reserved calls against that browser session's 20-call limit and 15 against the global 100-call limit in the rolling 24-hour window. Its four turns were also below the 30-turn conversation limit. The preceding turn independently received Google HTTP 503. None of these causes are interchangeable.

The first model input was 14,750 measured characters and the second 20,659, against the unchanged 24,000-character request cap. The five-game tool result occupied 5,871 serialized characters and retrieval 4,131, including repeated dashboard limitations. These are measured character counts, not token counts. The third model step was blocked locally before reservation; it did not consume another provider request. The initial question was only 29 characters and one prior successful memory pair had been included.

## Correction

Coach `3.3.1` applies bounded packing before reserving each request. It first replaces only exact repeated copies of the initial scope's limitations in native function responses with `limitations_from_initial_scope=true`. It copies the wire dictionary rather than modifying stored `ToolExecution.result`. Tool-specific retrieval limitations, complete passages, source IDs, all current observations/metrics and the current question remain unchanged.

If that lossless step is insufficient, whole oldest optional conversational memory pairs are removed, with an explicit omission count in the initial JSON. Per-step `coach_context` metadata records the actual history counts and number of repeated warnings suppressed. The existing context/schema hashes bind the actual transmitted request, not the larger stored original tool trace. Native model parts, opaque signatures and function-call IDs are preserved in RAM. Source eligibility and citations continue to use complete current-turn retrieval records.

Irreducible current data still fail before another reservation, with a clearer player-facing message about a smaller analysis window. No cap, quota, SDK retry, model, provider or account configuration is increased or reset. Prior failed turns remain immutable history; a new explicit send uses the corrected flow. No personal question or history was sent to Google during this investigation.

## Verification

Five new credential-free cases exercise warning deduplication without memory loss; whole-pair memory omission when necessary; refusal to truncate irreducible current observations; and the same authored five-game/retrieval/final-answer native replay with packing disabled versus enabled. The disabled flow reproduces `coach_context_limit` after two model calls. The enabled flow completes within the existing three-call/24,000-character limits, retaining five per-game notes, all three sources, citations, complete stored tool results and hashes of each actual provider input. These validate deterministic request construction, not live-model strategic quality.

Full API regression passed **286 tests**, with two optional PostgreSQL skips. All **55 offline evaluation cases** passed; Ruff lint/format and strict mypy passed. No Google request or personal replay was performed. Existing frontend behavior is unchanged; browser visual/E2E and actual PostgreSQL remain separate verification gates.
