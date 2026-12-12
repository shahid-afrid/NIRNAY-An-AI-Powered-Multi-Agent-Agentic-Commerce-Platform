# API

Base path: `/api/v1`. Authenticated endpoints (added later) will require a bearer access token.
CORS allows the origins listed in `CORS_ORIGINS`. Interactive docs are served by FastAPI at `/docs` while the backend runs.

## Errors

All errors use `{"error": {"code": "...", "message": "..."}}`. Validation errors (422)
also include `details: [{"field", "message"}]`.

## Health

`GET /api/v1/health` (no authentication)

```json
{"status": "ok", "service": "NIRNAY", "environment": "development"}
```

`GET /api/v1/health/db` (no authentication): `200 {"status": "ok", "database": "connected"}`,
or `503 {"status": "unavailable", "database": "unreachable"}` when PostgreSQL cannot be reached.

## Authentication

### `POST /api/v1/auth/register`

No authentication. Creates an account.

Request:

```json
{"email": "asha@example.com", "full_name": "Asha Rao", "password": "codeR2026"}
```

Rules: valid email (stored lower-case), non-blank name up to 120 characters, password of at
least 8 characters with letters and numbers (max 72 bytes).

Response `201`:

```json
{"id": "uuid", "email": "asha@example.com", "full_name": "Asha Rao", "created_at": "..."}
```

Errors: `409 email_taken`, `422 validation_error`.

### `POST /api/v1/auth/login`

No authentication. Request: `{"email": "...", "password": "..."}`.

Response `200`:

```json
{"access_token": "jwt", "token_type": "bearer", "expires_in": 3600, "user": {"id": "...", "email": "...", "full_name": "...", "created_at": "..."}}
```

Errors: `401 invalid_credentials` (the same for unknown email and wrong password).

### `GET /api/v1/auth/me`

Requires `Authorization: Bearer <access_token>`. Returns the current user.
Errors: `401 not_authenticated`, `401 invalid_token` (expired, tampered or unknown user).

Logout is handled by the client discarding its token; tokens expire after
`ACCESS_TOKEN_EXPIRE_MINUTES`.

## Dashboard

### `GET /api/v1/dashboard/summary`

Requires a bearer token. Returns counts for the signed-in user only:

```json
{"user": {"id": "...", "email": "...", "full_name": "...", "created_at": "..."}, "customer_type": null, "decision_receipts": 0, "orders": 0, "cart_items": 0}
```

## Catalogue

Reading the catalogue needs no login. Writing needs the `X-Admin-Key` header to match
`CATALOGUE_ADMIN_KEY` (writes are disabled when it is empty).

### `GET /api/v1/catalogue/variants`

Query parameters (all optional): `brand`, `min_price`, `max_price`, `min_ram_gb`,
`min_storage_gb`, `dedicated_gpu` (unknown GPUs never count as dedicated), `max_weight_kg`,
`availability`, `sort` (`price_asc` default, `price_desc`, `ram_desc`, `newest`), `page`
(default 1), `page_size` (default 20, max 100). Variants with an unknown price sort last.

```json
{"items": [{"id": "...", "sku": "...", "brand": "...", "family": "...", "model": "...", "ram_gb": 16, "listed_price": "52000.00", "missing_specs": ["battery_wh"], "data_status": "unverified"}], "total": 1, "page": 1, "page_size": 20}
```

### `GET /api/v1/catalogue/variants/{variant_id}`

One exact configuration with its brand, family and model. `404` if it does not exist.

### `GET /api/v1/catalogue/products/{product_id}`

A product family with all its variants.

### `POST /api/v1/catalogue/products` (admin key)

Creates a product with optional variants. `409 product_exists`, `409 sku_exists`,
`403 admin_key_required`.

### `POST /api/v1/catalogue/products/{product_id}/variants` (admin key)

Adds one variant to an existing product.

### `GET /api/v1/catalogue/variants/{variant_id}/evidence`

The evidence ledger for one configuration: each claim with its effective status, every value
sources gave (more than one means conflicting), the records behind it, the missing key specs and
a count per status.

```json
{"variant_id": "...", "claims": [{"claim": "ram_gb", "status": "verified", "values": ["16"], "records": [{"source_name": "...", "source_url": "https://...", "retrieved_at": "...", "status": "verified", "notes": null}]}], "missing": ["battery_wh"], "status_counts": {"verified": 9, "partially_verified": 1, "conflicting": 1, "unverified": 1, "outdated": 0}}
```

### `POST /api/v1/catalogue/variants/{variant_id}/evidence` (admin key)

Adds one evidence record: `claim`, `claim_value`, `source_name`, optional `source_url`,
`retrieved_at`, `status`, optional `notes`.

## AI

`GET /api/v1/health/ai` (no authentication): `{"configured": true, "model": "gemini-3.8-flash"}`.
It never calls Gemini and never returns the key.

When an AI-backed endpoint cannot get a usable answer it returns `ai_unavailable`: `503` when no
`GEMINI_API_KEY` is configured, `502` for timeouts, API errors or output that failed validation.

## Assistant

### `POST /api/v1/assistant/intent`

Requires a bearer token. Runs the Intent Agent on the customer's message.

Request: `{"message": "I need a laptop under 70k for coding", "session_id": null}` (send the
returned `session_id` to continue the same conversation).

Response:

```json
{"session_id": "...", "requirements": {"customer_type": "cs_student", "budget_max_inr": 70000, "primary_use": "programming", "secondary_uses": ["machine_learning"], "needs_dedicated_gpu": null, "follow_up_questions": []}, "follow_up_questions": [], "missing_essentials": [], "is_complete": true, "discarded": [], "source": "intent_agent"}
```

`discarded` lists values the model gave that the customer never stated (they are removed).
Errors: `404` for another user's session, `502`/`503 ai_unavailable`.

### `POST /api/v1/assistant/sessions`

Requires a bearer token. Starts a session from the customer's own form, so finding a laptop works
without Gemini. Request: `{"requirements": {...}}` with the same fields as the Intent Agent's
output; only budget and main use are essential. Nothing is read or guessed: the stored record's
source is `customer_form`. Returns `201` with the same shape as `/assistant/intent`, including
the questions still open when an essential field is empty. The web app offers this form whenever
`/assistant/intent` answers `ai_unavailable`, and as "Fill in a form instead" at any time.

### `GET /api/v1/assistant/sessions/{session_id}`

Requires a bearer token. The latest requirements of one of your sessions. `404` for sessions
that are not yours.

### `PUT /api/v1/assistant/sessions/{session_id}/requirements`

Requires a bearer token. Saves the customer's corrected requirements as a new snapshot with
`source: "customer_edit"`; earlier snapshots are kept. Request: `{"requirements": {...}}` with the
same fields as the Intent Agent output. Clearing an essential (budget, main use) makes the
session incomplete again.

### `POST /api/v1/assistant/sessions/{session_id}/research`

Requires a bearer token and complete requirements (`400 requirements_incomplete` otherwise).
Runs the Research Agent and returns the catalogue candidates with their evidence, exclusion
counts and notes. `summary` is a short written summary from Gemini when it is configured and the
summary passed the grounding check; otherwise it is `null` and `summary_status` says why
(`unavailable` or `rejected`). The candidates never depend on Gemini.

### `POST /api/v1/assistant/sessions/{session_id}/compare`

Requires a bearer token. Request: `{"variant_ids": ["...", "..."]}` (2 to 4 different exact
variants). Returns the requirement targets with their reasons and, per variant, each check
(`met`, `partly`, `not_met`, `unknown`) with the value that decided it, plus advantages and
disadvantages. `scores` ranks the variants, highest first, with each score component's points,
reasons and missing evidence, and any deducted limitations (see `docs/DECISION_ENGINE.md`).
The result is saved. Errors: `400 duplicate_variants`, `404` unknown variant,
`422` wrong number of variants.

### `POST /api/v1/assistant/sessions/{session_id}/decide`

Requires a bearer token. Request: `{"variant_ids": [...], "selected_variant_id": "..."}` (1 to
4 variants; the selected one is optional and must be among them). Returns `verdict` (BUY, WAIT,
ALTERNATIVE or AVOID, the selected and any alternative SKU, score, confidence, reasons with the
rule that fired, missing evidence), `explanation` (headline, why, compromises, missing
information), `explanation_source` (`gemini` or `template`), `warnings` and the scored
`comparison`, and `receipt_id` of the Decision Receipt saved for it. Errors as for compare,
plus `422` when the selected laptop is not compared.

## Decision Receipts

### `GET /api/v1/receipts`

Requires a bearer token. The customer's own receipts, newest first: `id`, `verdict`,
`created_at`, `product_name`, `score`.

### `GET /api/v1/receipts/{receipt_id}`

Requires a bearer token. The saved receipt (`content`, see `docs/DECISION_ENGINE.md`) and
`changes_since`: what is different in the catalogue now. Another customer's receipt gives
`404`.

## Agent journey

### `POST /api/v1/assistant/journey`

Requires a bearer token. Request: `{"message": "...", "session_id": "...", "goal": "decide",
"variant_ids": [...], "selected_variant_id": "...", "confirm_despite_verdict": false}` (a
message, a session to continue, or both; chosen laptops are optional; `goal` is `decide`,
`buy` or `track`, which needs neither). Runs the request through the LangGraph workflow and returns
`session_id`, `requirements`, `requirements_complete`, `follow_up_questions`, the `research`
result, the `decision` with its `receipt_id`, `next_actions` for the verdict, the `cart` after
a purchase step, the `checkout` summary (lines, total, blockers, notices, sandbox notice), the
`ownership` overview for `track`, `awaiting` (what NIRNAY needs from the customer to go on, such as
`requirements` or `change_requirements`), `error` (agent, code and message when a step failed)
and `steps` (each agent that ran, its status, start time, duration and a short detail), plus the
`run_id` under which the steps are saved.

The response is `200` even when a step fails, because earlier steps (for example a saved
requirement) still count; check `error`. Without Gemini, a free-text message gives the error
`ai_unavailable`; the requirement form keeps working.

### `GET /api/v1/assistant/sessions/{session_id}/activity`

Requires a bearer token. The saved agent steps for the customer's own session, newest first:
`run_id`, `agent`, `status`, `started_at`, `duration_ms`, `detail`, `error_code`. Another
customer's session gives `404`.

## Cart

All cart endpoints need a bearer token and act only on the customer's own cart.

| Method and path | What it does |
| --- | --- |
| `GET /api/v1/cart` | Items with today's price beside the price when added, `known_total`, and how many prices are unknown |
| `POST /api/v1/cart/items` | `{"variant_id", "receipt_id"?}`; adding a laptop already in the cart changes nothing. `404` unknown laptop, `409 out_of_stock` |
| `PATCH /api/v1/cart/items/{id}` | `{"quantity": 1-3}` |
| `DELETE /api/v1/cart/items/{id}` | Removes the item |
| `GET /api/v1/cart/items/{id}/price` | Observed shop offers and the deal check (see `docs/AGENT_DESIGN.md`) |

### `PUT /api/v1/catalogue/variants/{variant_id}/sandbox-stock`

Admin key required (`X-Admin-Key`). Request: `{"units": 0-1000}`. Sets the sandbox store's test
stock for a laptop and returns the variant.

## Checkout

### `GET /api/v1/checkout/summary`

Requires a bearer token. Re-reads price and stock for every cart line now and returns `lines`
(price today, price when added, `price_change`, line total), `total`, `blockers` (unchecked
price, not enough sandbox stock, out of stock at shops, empty cart), `notices`,
`requires_acknowledgement` (true when any price changed since it was added), a `fingerprint`
that changes whenever a line, quantity or price changes, and the sandbox label. Reading the
summary never places an order or starts a payment.

### `POST /api/v1/checkout/approve`

Requires a bearer token. Request: `{"fingerprint": "...", "approve": true,
"acknowledge_price_changes": false}`. `approve` must be literally `true`. The fingerprint must
match the summary as it is now, or the customer is asked to review again (`409
summary_changed`); price changes since adding must be acknowledged (`400
acknowledgement_required`); a summary with blockers cannot be approved (`409
checkout_blocked`). Returns `approval_id`, `total` and `expires_at` (15 minutes). An approval
can be used once and does not place an order or take a payment by itself.

### `POST /api/v1/checkout/place`

Requires a bearer token. Request: `{"approval_id": "...", "simulate_outcome": "success"}`
(`decline` simulates a declined payment). Needs an unused, unexpired approval of the summary
as it is now. In one transaction it locks and takes sandbox stock, writes the order with price
snapshots, charges the sandbox provider and confirms the order, marks the approval used and
empties the cart. A declined payment returns the order with status `failed`; stock, cart and
approval are left as they were. Errors: `404` approval not found, `409 approval_used`,
`409 approval_expired`, `409 summary_changed`, `409 checkout_blocked`, `409 insufficient_stock`.

The sandbox provider receives only an amount. No card number, CVV, UPI id or bank detail is
requested, stored or logged, and no money moves.

Send an `Idempotency-Key` header (8 to 80 characters, one per payment attempt) so a retry cannot
charge twice. A request with a key that was already used for this approval returns the first
order with status `200` and the header `Idempotent-Replayed: true`, without charging or taking
stock again; this holds even when both requests arrive at the same moment. The same key with a
different approval returns `409 idempotency_key_reused`. A declined attempt is replayed as
declined, so the next attempt needs a new key. The web app makes a new key for each attempt and
keeps it only when the server never answered, so retrying after a dropped connection is safe.

## Orders

### `GET /api/v1/orders`

Requires a bearer token. The customer's own sandbox orders and declined attempts, newest first:
`[{"id", "status", "total_amount", "currency", "created_at", "is_sandbox", "item_count", "title"}]`.
`status` is `confirmed` or `failed` (payment declined, nothing ordered). `title` is the first
laptop's name, with "and N more" when the order holds several.

### `GET /api/v1/orders/{order_id}`

The order with each laptop's name and the unit price paid, as snapshotted at checkout, and its
latest sandbox payment (`reference`, `status`, `failure_reason`). Another customer's order is `404`.

## Ownership

### `GET /api/v1/ownership`

Requires a bearer token. The ownership dashboard: every laptop from the customer's confirmed
orders with its coverage, and two lists built from it:

- `coming_up`: periods still running with a known end date, soonest first, each with
  `days_left` and `soon` (a return window with 7 days or fewer left, a warranty with 30 or fewer).
- `open_questions`: periods no source answers (`unknown`) or where sources disagree
  (`conflicting`), with the note on what to check.

Also `total_paid` (confirmed orders only) and `any_sandbox`. Declined attempts add nothing.

### `GET /api/v1/ownership/orders/{order_id}`

Requires a bearer token; another customer's order is `404`. Returns the order's items, each with
its `coverage` (warranty and return window), a `timeline` of what has happened (order created,
paid or declined in the sandbox) and, for sandbox orders, a `sandbox_note`.

Each coverage entry has a `status`:

| Status | Meaning |
| --- | --- |
| `active` / `ended` | A verified source states the period; `ends_on` and `days_left` are counted from the order date |
| `unconfirmed` | Only unverified or outdated sources state it; the date is shown with that warning |
| `conflicting` | Sources disagree; every value is listed and no date is worked out |
| `unknown` | No source states it; nothing is assumed |

A declined order bought nothing, so its items have no coverage.

### `POST /api/v1/ownership/orders/{order_id}/questions`

Request: `{"question": "When does my warranty end?"}` (3 to 300 characters). Response:
`{"question", "answer", "answer_source": "gemini" | "template", "warnings"}`. Gemini words the
answer from the order record only. An answer that contains a number not in the record, or that
describes a sandbox order as shipped, delivered or refunded, is replaced by a plain answer built
from the record, and `warnings` says why. Without Gemini the plain answer is returned.
