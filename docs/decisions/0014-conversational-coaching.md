# ADR 0014 — Match the conversational question, not every available report

- Date: 2026-12-07
- Status: Implemented; bounded demo outputs explicitly reviewed with remaining limitations

## Observed problem

Two saved personal questions asked whether the player's compositions were in the current meta. Both read five games and returned performance praise and five per-game notes. One called second places victories despite zero first places. Another classified units by cost without a retrieved cost reference. No current-meta reference or knowledge retrieval supported either comparison. Successful JSON/evidence-ID validation had not established semantic relevance or correctness.

The native terminal schema required a note per returned game whenever any batch was read. That report requirement, combined with a long rule-heavy prompt and a recap rendered before the actual answer, encouraged the same report structure on a short follow-up. Automatic context contained match scope but did not explicitly distinguish missing meta coverage from available local results. This is a concrete implementation finding, not evidence that a particular model lacks vocabulary or is comparatively weak.

## Decisions

1. Preserve the native bounded SDK loop, provider, quotas, current-turn evidence validation, read-only tools, private routes and immutable stored history. No new agent framework or unvalidated meta feed is added.
2. A tool batch is evidence, not automatically a presentation request. Require native exact per-game coverage only when the server recognized the requested recent window. A generic conversational response may cite a batch with no `match_observations` and no `match_window`. If a response voluntarily supplies game notes, retain the existing complete/unique-index validation. Historical reports remain readable. This narrows the automatic-report rule from ADR 0012 without weakening explicitly requested coverage.
3. Coach `3.4.0`, refined to `3.4.1`, prioritizes the current question, proportional detail, direct clarification and question-specific uncertainty. It distinguishes concepts, personal results and current-meta comparisons. No universal positive-performance preamble or repeated catalog of round-history limitations is prescribed.
4. Include truthful server-owned `reference_coverage` in the initial data: curated compatible notes/local lobby observations exist, but no verified current-meta benchmark is implemented. Strong personal results and provided guide summaries cannot establish current-meta membership. The model should state this missing reference directly rather than substitute a favorable win/Top 4 report.
5. Add optional backward-compatible `placement_counts` to current recent batches, calculated in Python; never turn Top 4/second place into first-place wins. Remove `rarity` only from model-facing single-snapshot tool data; normalized snapshots/hashes remain unchanged. Explicit compatible catalogue cost remains usable through the existing pattern reference.
6. Render the answer before an optional recap. The insufficient-evidence message no longer asserts that the player necessarily has a small match sample: missing meta references and missing observations are different limitations. No evidence/debug catalog is added to player screens.
7. Record explicit manual agent reviews of actual outputs separately from orchestration tests. Preserve the failed provider attempt and actual usage. Keep real-profile transcripts private and never replay them to Google under demo authorization. An owned fictional multi-turn check verifies the new behavior without claiming a controlled before/after model experiment.

## Limits

The real demo replies became directly relevant and stopped producing unsolicited game notes. They still used unnecessary retrieval and methodological jargon; the last clarification overstated the need for round-by-round transitions to compare against an external meta reference. These are explicitly reviewed weaknesses, not hidden behind passing tests. Generic prose factuality and naturalness are not guaranteed by reference validity. Broader reviewed examples and a controlled model comparison remain separate work.

The existing model was retained. No experiment here isolates model strength from prompt, question, data or corpus changes. Adding more arbitrary documents, raising temperature or removing grounding protections would not establish correctness or fix absent current-meta data.
