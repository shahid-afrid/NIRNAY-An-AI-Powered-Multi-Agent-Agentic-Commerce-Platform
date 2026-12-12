# Architecture

Status: initial design (commit 01). Updated as the system is built.

## System shape

NIRNAY is a modular monolith: one FastAPI backend, one React frontend, one PostgreSQL database.

Request path: React page → frontend API service → FastAPI route → application service →
repository → PostgreSQL. Agent requests go route → LangGraph graph → the node(s) the current
action needs → services. Gemini is called only from the backend.

## Backend layers

| Layer | Location | Rule |
| --- | --- | --- |
| Routes | `app/api/` | No business logic |
| Services | `app/services/` | Business rules, transactions |
| Agents | `app/agents/` | Agent modules; prompts, tools, state and graph kept in separate files |
| LLM client | `app/llm/` | Timeouts, retries, structured-output validation |
| Repositories | `app/repositories/` | All SQL access |
| Models / schemas | `app/models/`, `app/schemas/` | SQLAlchemy tables / Pydantic contracts |
| Core | `app/core/` | Settings, logging, security, errors |

## Agent workflow (LangGraph)

1. New request → Intent. Missing essentials → follow-up questions, stop.
2. Requirements ready → Research → Decision → customer.
3. Compare more → Research → Decision.
4. Choose a variant → Shopping.
5. Checkout → summary → explicit approval → sandbox payment → order.
6. Order created → Ownership.

## Initial database design

| Table | Purpose |
| --- | --- |
| users, user_profiles | Accounts and preferences |
| shopping_sessions, customer_requirements | Agent conversations and validated requirements |
| products, product_variants | Model families and exact configurations |
| product_evidence, product_prices | Claim-level evidence; price observations over time |
| product_comparisons, decision_receipts | Comparison results and stored receipts |
| carts, cart_items | One active cart per user |
| inventory | Stock per variant for the sandbox merchant |
| orders, order_items, payments | Idempotent orders with price snapshots; sandbox payment outcomes, no card data |
| ownership_records | Warranty, documentation and support data where evidenced |
| agent_execution_logs | Per-node execution tracking |

Order creation runs in one transaction with `SELECT … FOR UPDATE` on inventory rows and a unique
idempotency key per user.

## Implemented models (commit 06)

`users`, `user_profiles`, `products`, `product_variants`, `product_evidence`, `carts`,
`cart_items`, `orders`, `order_items`, `decision_receipts`. All use UUID primary keys and
`created_at` / `updated_at`. Check constraints enforce lower-case emails, positive prices and
quantities, valid evidence statuses, valid order statuses and valid verdicts. Orders are unique
per `(user_id, idempotency_key)`. The remaining tables are added with the features that need them.

## Migrations

Alembic reads `DATABASE_URL` from the backend settings. Run from `backend/`:

```bash
alembic upgrade head                              # apply all migrations
alembic revision --autogenerate -m "describe it"  # after changing models
alembic downgrade -1                              # undo the last migration
alembic check                                     # fails if models and migrations differ
```

## Errors and transactions

- Services raise `AppError` subclasses (`NotFoundError`, `ConflictError`, `UnauthorizedError`,
  `ForbiddenError`) from `app/core/errors.py`; routes never build error responses by hand.
- Every error response is `{"error": {"code": "...", "message": "..."}}`; validation errors add
  `details` with the field names. Unexpected exceptions are logged and return a generic 500.
- Repositories (`app/repositories/`) contain all queries. Services wrap each unit of work in
  `app.db.transaction.transaction(db)` so it commits or rolls back as a whole.

## Research service (commit 21)

`app/services/research_service.py` turns requirements into candidates. Hard requirements
(avoided or non-preferred brand, operating system, budget + 10% stretch, minimum RAM, dedicated
GPU, out of stock) exclude a variant only when its data clearly fails them; unknown data never
excludes. Each candidate carries its price fit (`within_budget`, `over_budget_stretch`,
`price_unknown`, `no_budget`), its evidence claims, and its missing, conflicting and outdated
claims.

## Sandbox store inventory (commit 36)

`product_variants.sandbox_stock_units` is the stock of the NIRNAY sandbox store, which exists so
the sandbox checkout can be tried end to end. It is test inventory, not real shop stock (that is
`availability`, taken from sources). `NULL` means the sandbox store does not sell the laptop.
The seed gives each seeded laptop 5 units; admins can change it with
`PUT /catalogue/variants/{id}/sandbox-stock`.

`InventoryService.take` locks the variant rows with `SELECT ... FOR UPDATE`, always in id order
so two checkouts cannot deadlock, checks every line and only then decrements, all inside the
order's transaction. A second buyer of the last unit waits for the first and is then refused.
The cart refuses quantities above what is left, and checkout lists stock problems as blockers.
