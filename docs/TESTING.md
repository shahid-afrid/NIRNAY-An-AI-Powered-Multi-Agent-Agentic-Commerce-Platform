# Testing

Every number NIRNAY shows comes from tested code, so the tests check behaviour a customer would
notice, not implementation details. Nothing here calls Gemini or a real payment provider: agent
tests use a scripted stand-in for the model (`tests/fakes/llm.py`) and checkout uses the sandbox
provider.

## Run them

```bash
# Backend: needs PostgreSQL with a nirnay_test database (docker compose up -d db creates it)
cd backend
pytest -q

# Frontend
cd frontend
npm test          # Vitest and Testing Library
npm run lint      # oxlint
npm run build
```

## What the backend tests cover

| Area | Examples |
| --- | --- |
| Requirements | Budgets are only taken from the customer's words; a form-started session needs no AI |
| Evidence | Missing, conflicting and outdated facts are reported, never counted in a laptop's favour |
| Scoring and verdicts | Weights add up to 100; each verdict rule (AVOID, ALTERNATIVE, WAIT, BUY) fires on its own case |
| Generated text | Explanations and answers with numbers not in the facts are replaced by templates |
| Receipts | Saved as they were decided; later price or stock changes are listed next to them |
| Cart and price | Prices only from observed offers; quantity limits; a price change since adding is shown |
| Checkout | Approval tied to the exact summary, single use, 15 minutes; sandbox payment only |
| Concurrency | Two buyers for the last unit, a double click, and two requests with one idempotency key each end with one order |
| Ownership | Warranty and return dates only from sources; unknown stays unknown; sandbox orders say so |
| Access control | Every customer route needs a token (checked for all routes in the OpenAPI schema), catalogue changes need the admin key, and another customer's sessions, cart, approvals and orders are not found |

The access control tests read the route list from the OpenAPI schema, so a route added later is
checked without anyone remembering to add it.

## End-to-end

`frontend/e2e/journey.e2e.js` drives the real app with Playwright at desktop and phone sizes: sign
up, requirements from the form, find laptops, a verdict, add to cart, approve and pay in the
sandbox, then the order page and the ownership dashboard. See `frontend/e2e/README.md` to run it.
Its first run found that the browser was not allowed to send the `Idempotency-Key` header (the
CORS preflight refused it), which the unit tests could not see; that is fixed and now has its own
test.

## What the frontend tests cover

Each page is rendered with Testing Library against a mocked API: empty, loading and error states,
the sandbox labels, the honest wording for unknown prices and unknown warranty, that a declined
payment is shown as declined, that a retried payment reuses its idempotency key, and that the
assistant can run from the form when Gemini is unavailable.
