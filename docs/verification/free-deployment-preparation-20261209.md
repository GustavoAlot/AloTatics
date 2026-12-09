# Free deployment preparation — 2026-12-09

## Actual local results

- Public artifact: `.artifacts/deploy/alotactics-portfolio-v1.zip`, **31,201,909
  bytes**, exactly three reviewed public files. SHA-256:
  `db1e92dd586b5dea32459cc7499262a3fe3e43d8f02cc03ad29096a546acd1e8`.
- The real Render build script installed that local archive, without dependency
  reinstallation/network download, into its digest-addressed release directory.
- A production frontend build used the explicit public build script and API origin.
  The temporary API served the installed Release copy, not the private DB.
- The real GET-only deployment verifier passed on loopback: 556 reference games,
  69 stored matches, two examples, seven saved answers, the original Insight date,
  exact CORS, read-only OpenAPI and absent private administrative routes.
- The preview stopped through actual `q` + Enter input. A preliminary verifier was
  interrupted by stopping its server too soon; the completed check used the local
  IPv4 origin and returned `status=passed`. No hosted success is inferred from it.
- Final resumed backend regression: **474 passed, 3 optional PostgreSQL tests skipped**.
  Web regression: **70 passed**. Ruff lint/format, strict mypy, ESLint, TypeScript,
  formatting and production build passed.
- A source allowlist scan covered 427 files at that check, plus all four existing
  Git commits. No credential patterns/private database files were found. Later
  deployment documentation/scripts are also reviewed before staging. Runtime files
  and the binary Release archive remain ignored.

On resumption, a Windows preview teardown that had exceeded its wait budget was
addressed with a three-second graceful server shutdown and a direct owned-child
handle fallback. The added regression passed; the actual resumed production
preview built, served its HTTP checks and shut both processes down successfully.
Ports 3001/8001 were released; the existing private API on 8000 was preserved.

## Publication boundary

The owner confirms `https://github.com/GustavoAlot/AloTatics.git` and requests local
Git/VS Code publication on `main`, with separate commits. The connected ChatGPT
GitHub account is different and cannot access that destination through its tool;
it is not used for publication. Native Git verified the public remote exists and
has no refs before upload. Repository-local author/remote configuration now uses
the confirmed account's verified public noreply identity; global Git configuration
was not changed.

The implementation commits on `main` are:

- `de0a308` — observed lobbies and materialized high-elo statistics.
- `40231d3` — scoped coaching/Insights and curated RAG.
- `6bfb0c5` — player-facing views and recorded portfolio experience.
- `b892a60` — reviewed real-data export/read-only runtime.
- `a1f8a29` — verified Release delivery and free-host configuration.

The documentation/verification commit follows these five. A remote push is an
independent operation after this source preparation; consult the actual remote
`main` and the final operator result rather than inferring upload from local commits.

Prepared source configuration pins a **future** `portfolio-data-v1` public asset
at that repository, with the actual local archive hash. It does not assert the
Release is uploaded or that Render/Vercel projects exist. No host account credentials,
paid resource or provider secret is included in source. Hosted checks, actual
account eligibility/limits, Riot registration/policy and browser visual QA remain
separate external results.

See [deployment instructions](../deployment/vercel-render.md),
[ADR 0020](../decisions/0020-free-portfolio-delivery.md) and
[learning lesson 23](../learning/23-publicacao-gratuita.md).
