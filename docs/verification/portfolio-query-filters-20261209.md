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

The source fix was published as `8ab2eea`. Render automatic deploys are disabled,
so a Git push alone did not update the live API. An initial status check on
2026-12-10 still returned 422; the public OpenAPI still showed the old numeric
literal schemas. The owner then reported another completed deployment.

### Hosted confirmation — 2026-12-10

The revised GET-only verifier passed against
`https://alotactics-portfolio-api.onrender.com` and
`https://alo-tatics-bay.vercel.app`, returning:

```json
{
  "dashboard_filter_checks": 7,
  "examples": 2,
  "insight_recorded_at": "2026-12-05T15:52:45.492008Z",
  "private_routes_blocked": true,
  "read_only": true,
  "reference_games": 556,
  "saved_answers": 7,
  "status": "passed",
  "stored_matches": 69
}
```

This covers the six supported limit/queue pairs, explicit set/patch filtering,
a returned match detail, public saved content, exact CORS, private-route/read-only
checks and HTTP 200 for the five pages. The actual public snapshot also passed
local HTTP reads with 10/20/50 ranked Set 19 matches; its normal-queue selection
correctly returned zero. Saved data was not refreshed or rewritten. These checks
verify the reported query-contract fix; they do not claim full browser rendering,
mobile/keyboard QA or new model-quality evaluation.

Relevant contracts: [FastAPI query conversion](https://fastapi.tiangolo.com/tutorial/query-params/),
[Pydantic literal validation](https://docs.pydantic.dev/latest/api/standard_library_types/#literals).
