# NIRNAY

**An AI-Powered Multi-Agent Agentic Commerce Platform**

*Make Every Purchase a Wise Decision. Don't just buy. Know why.*

> Status: **1.0.0**. The whole journey works end to end, from requirements to a sandbox order and
> an ownership dashboard. Checkout is a sandbox: no money moves. Built in small, verified
> commits; see [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md) and [CHANGELOG.md](CHANGELOG.md).

## What NIRNAY is

NIRNAY is an honest, evidence-first shopping companion. It does not try to sell; it helps a
customer decide. For a given need it can answer:

| Verdict | Meaning |
| --- | --- |
| **BUY** | The product is a good match. |
| **WAIT** | The timing or price is not ideal. |
| **ALTERNATIVE** | Another product better matches the need. |
| **AVOID** | The product has significant risks or does not meet the requirements. |

The first category is **laptops in the Indian market**, for students, developers, data science
and AI learners, working professionals, everyday users and gamers.

## The problem

Customers often spend money on products without enough reliable information to know whether
those products meet their requirements. Specifications are confusing, prices differ across
sellers, reviews are of mixed reliability, discounts are hard to judge, and the journey from
research to checkout to after-sales support is fragmented.

NIRNAY addresses this through coordinated AI agents, structured product evidence, transparent
decision-making and a customer-controlled shopping journey.

## Features

- Natural-language requirement capture with follow-up questions for missing essentials, or a
  form that needs no AI.
- Curated catalogue of **exact laptop variants**, each claim linked to an evidence record
  (source, retrieval time, verification and freshness status).
- Deterministic, configurable scoring in Python; Gemini only explains computed results.
- **Decision Receipts** that record requirements, matches, compromises, risks, alternatives,
  evidence and missing information, and can be revisited.
- Cart, inventory validation and a clearly labelled **sandbox** checkout that needs explicit
  customer approval and is idempotent.
- Order history and an ownership dashboard for post-purchase support: warranty and return dates
  from sources only, what is coming up, and what no source answers yet.

## Architecture

A modular monolith:

```
React (Vite) frontend  ──HTTP/JSON──>  FastAPI backend  ──SQL──>  PostgreSQL
                                           │
                                           ├─ services (catalogue, evidence, scoring, cart, checkout, orders)
                                           └─ LangGraph workflow ── six agents ── Gemini (backend only)
```

The six agents are **Intent, Research, Decision, Shopping, Checkout and Ownership**. They are
modules in one application, coordinated by LangGraph, and only the agents needed for the
customer's current action run. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[docs/AGENT_DESIGN.md](docs/AGENT_DESIGN.md).

## Technology stack

| Area | Technology |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy 2.0 (SQL access), Alembic |
| Frontend | React (Vite), JavaScript, HTML, CSS |
| Database | PostgreSQL |
| AI | Google Gemini API, LangChain, LangGraph |
| Tooling | Git, GitHub, VS Code, Postman |

No Redis, Celery, vector database or microservices are used unless a real requirement appears.

## Repository layout

```
backend/    FastAPI application, agents, services, migrations, tests
frontend/   React application
docs/       Architecture, agent design, decision engine, API and development log
```

## Setup

### Database

NIRNAY needs PostgreSQL 14 or newer. The quickest way is Docker:

```bash
docker compose up -d db     # creates databases nirnay and nirnay_test
```

Or install PostgreSQL yourself and create a `nirnay` user with databases `nirnay` and
`nirnay_test`. Then create the schema from `backend/` with `alembic upgrade head`, and check the connection
at `GET /api/v1/health/db` once the backend runs.

Load the curated laptop catalogue (safe to run more than once):

```bash
python -m app.seed.load_catalogue
```

### About the catalogue data

The starter catalogue (`backend/app/seed/laptops.json`) is deliberately small: 5 exact
configurations from Apple, Lenovo and HP. Every value comes from a named source with the date it
was read (Apple's and Lenovo's own spec pages, and a third-party listing for HP, marked
"partially verified"). Values no source confirmed, such as the Lenovo battery size, are left empty
with a note. Prices are dated observations: the ones in the seed are more than 30 days old and are
marked **outdated**, not presented as today's price. No availability has been checked yet, so it is
"unknown".

### Backend

Requires Python 3.11 or newer.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload      # http://localhost:8000/api/v1/health
pytest                             # run backend tests
```

### Frontend

Requires Node.js 20 or newer.

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev                        # http://localhost:5173
```

### Everything with Docker

```bash
cp backend/.env.example backend/.env      # set JWT_SECRET_KEY (and GEMINI_API_KEY if you have one)
docker compose --profile app up --build   # http://localhost:8080
docker compose exec api python -m app.seed.load_catalogue
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) before putting it on a server.

### Environment variables

Copy the examples and fill in real values. Real `.env` files are git-ignored.

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

| Variable | Where | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | backend | PostgreSQL connection string |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | backend | Access tokens |
| `CORS_ORIGINS` | backend | Allowed frontend origins |
| `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS` | backend | Gemini client (backend only) |
| `CATALOGUE_ADMIN_KEY` | backend | Turns on catalogue editing through the API (empty: off) |
| `VITE_API_BASE_URL` | frontend | Backend API base URL |

## Honesty rules

- No invented specifications, prices, reviews, sources, warranties or orders.
- Missing or conflicting evidence is shown, never hidden or counted as positive.
- No order or payment happens without explicit customer approval.
- Sandbox checkouts are never presented as real purchases, and raw card data is never stored.

## Documentation

Features are specified with [Spec Kit](https://github.com/github/spec-kit) under `specs/`, guided
by the project constitution in `.specify/memory/constitution.md`. Product and design direction
live in `PRODUCT.md` and `DESIGN.md`.

- [Architecture](docs/ARCHITECTURE.md)
- [Agent design](docs/AGENT_DESIGN.md)
- [Decision engine](docs/DECISION_ENGINE.md)
- [API](docs/API.md)
- [Testing](docs/TESTING.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Security](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [Development log](docs/DEVELOPMENT_LOG.md)
