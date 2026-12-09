# Portfolio dashboard query filters — 2026-12-09

## Actual failure

The owner reported blank overview/history pages and browser HTTP 422 responses,
while recorded Coach conversations remained readable. The public deployment was
still serving the original portfolio factory. After an initial cold-request
timeout, bounded readiness and direct GET checks reproduced:

| Dashboard query | Observed hosted result before the fix |
| --- | --- |
| No query parameters | HTTP 200, 20 matches |
| `?limit=20` | HTTP 422, `invalid_filter` |
| `?queue_id=1100` | HTTP 422, `invalid_filter` |
| `?limit=20&queue_id=1100` | HTTP 422, `invalid_filter` |

The frontend's `analytics/api.ts` always serializes `limit` and `queue_id` through
`URLSearchParams`, including for default selections. The public route declared
numeric `Literal` parameters. Pydantic validated those incoming strings against
integer literals without the integer conversion needed at the HTTP boundary;
the omitted defaults were already Python integers and therefore worked.

The original deployment verifier requested the dashboard without parameters.
HTTP 200 from the five HTML pages also did not prove their JavaScript requests
succeeded. That limited check passed while the actual browser request failed.
This was a public query-contract bug, not missing saved data or an AI failure.

## Correction and preserved boundaries

`demo/portfolio_app.py` now parses the query values as integers, then enforces
the same explicit supported values as the private analytics route: limits
10/20/50 and queues 1090/1100. The limit range, set/patch bounds, selected-player
scope, immutable snapshot, response contract, read-only endpoints, CORS and
disabled provider clients remain intact. Unsupported values still return 422.

`test_portfolio.py` adds an actual TestClient HTTP regression. Before the fix,
the valid browser-serialized case failed with 422. After the fix, all seven
portfolio tests passed, including 18 supported limit/queue/scope combinations,
an incompatible-set empty result and 13 malformed/unsupported cases. These
tests use owned synthetic records, not provider calls or the private database.

`verify_portfolio_deployment.py` now sends the browser's explicit default query,
checks every supported limit/queue combination, verifies an available set/patch
scope and opens a real returned match detail. It also retains readiness, mode,
exact CORS, private-route, saved-content and HTML checks. It still does not
execute browser JavaScript or replace visual/mobile/keyboard QA.

## Validation and rollout

The targeted seven-test portfolio suite passed, followed by the full API suite:
**476 passed, three optional PostgreSQL tests skipped**, in 77.42 seconds. All
**70 web tests** passed. Ruff lint, Ruff formatting and strict mypy (124 app files)
passed. No frontend source changed, so no new frontend build is claimed for this
backend/query-verifier change. Git whitespace checks also passed.

The source fix requires a new deploy of the Render API. Render automatic deploys
are disabled, so a Git push alone does not establish that the live service is
fixed. Repeat the revised verifier after the owner deploys the corrected commit;
retain the pre-fix observations above rather than rewriting them as success.

Relevant contracts: [FastAPI query conversion](https://fastapi.tiangolo.com/tutorial/query-params/),
[Pydantic literal validation](https://docs.pydantic.dev/latest/api/standard_library_types/#literals).
