# NIRNAY backend

FastAPI modular monolith. The application code is added from commit 02.

| Folder | Responsibility |
| --- | --- |
| `app/api/` | HTTP routes only: validate, call a service, shape the response |
| `app/core/` | Settings, logging, security helpers, error types |
| `app/services/` | Business logic (catalogue, evidence, scoring, cart, inventory, checkout, orders, ownership) |
| `app/agents/` | The six agents, with `prompts/`, `tools/`, shared state and graph construction kept separate |
| `app/llm/` | Gemini client (timeouts, retries, output validation) |
| `app/db/` | Engine, sessions, transaction helpers |
| `app/models/` | SQLAlchemy models |
| `app/repositories/` | Database access per aggregate |
| `app/schemas/` | Pydantic request and response models |
| `migrations/` | Alembic migrations (from commit 07) |
| `tests/` | Unit, API, integration and agent workflow tests |
