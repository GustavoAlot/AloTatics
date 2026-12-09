# ADR 0020 — Immutable release delivery and free-host readiness

- Date: 2026-12-09
- Status: Implemented locally; source upload and hosted validation are separate results

## Decision

Use Vercel Hobby for the existing Next.js frontend and exactly one Render Free
Python service for ADR 0019's read-only API. Preserve the modular monolith and its
typed HTTP boundary. Do not deploy the live/private factory or add a hosted DB,
worker, billing-dependent service, GPU, provider key or global tool installation.

The reviewed public projection is packaged as a three-file ZIP. Its immutable
GitHub Release URL and actual SHA-256 are pinned in `render.yaml`; the archive
stays outside source history. The build downloads only credential-free GitHub
release URLs, restricts redirect hosts, enforces time/size budgets and manually
extracts a flat allowlist. It verifies the outer archive, inner manifest, public
contracts and reference scope/tables before atomically publishing the installed
directory. Cached data must match the pinned archive's manifest too. Partial,
modified or unsafe artifacts are not served.

Download/extraction happens at **build time**, never per startup or visitor. The
runtime reads the installed immutable reference. This fits an ephemeral filesystem
because no runtime modifications are required for durability. The only permitted
public data update is another reviewed export/archive/tag/checksum and deployment.

The explicit frontend build validates the public API origin and compiles
`NEXT_PUBLIC_PORTFOLIO_MODE=true`. Hosted bootstrap performs a bounded, cancellable
readiness stage for up to 90 seconds, explains cold startup and offers manual retry.
Only health GETs are repeated; generation and sync are untouched. Wrong/private
readiness or configuration fails before player lookup. Existing local operation
does not enable this stage by default.

CORS starts with no browser origins until the actual Vercel production origin is
known. The operator then configures that exact HTTPS origin in Render. Do not
guess domains, permit `*` or treat CORS as authentication. Render automatic deploys
are off to keep data/release selection explicit.

## Evidence and limits

The actual 269.1 MiB reference was packaged into a 31,201,909-byte archive and
successfully installed by the real build script from that local archive. Offline
tests cover roundtrip/cache tampering, traversal/extra members, wrong checksums,
restricted URLs and redirect hosts. Frontend tests cover sleeping/HTML responses,
cancellation, the finite budget and refusal of private configuration. Actual
hosted limits, upload/download, CORS/TLS and browser behavior require live checks;
local success does not claim those checks completed.

The owner requested local Git/VS Code publication on `main` with commits separated
by responsibility. Git authentication is independent of the ChatGPT connector's
account. Source preparation does not authorize using a different account, force
push, paid upgrades or committing private runtime files.
