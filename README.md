<p align="center">
  <img src="docs/readme/hero.svg" width="100%" alt="NIRNAY. Don't just buy. Know why. Every laptop gets one of four verdicts: BUY, WAIT, ALTERNATIVE or AVOID.">
</p>

<p align="center">
  <img alt="Version 1.0.0" src="https://img.shields.io/badge/version-1.0.0-123c46">
  <img alt="Checkout: sandbox only" src="https://img.shields.io/badge/checkout-sandbox_only-8a5a00">
  <img alt="pytest: 242 tests" src="https://img.shields.io/badge/pytest-242_tests-123c46">
  <img alt="Vitest: 32 tests" src="https://img.shields.io/badge/Vitest-32_tests-123c46">
  <img alt="Playwright: 2 journeys" src="https://img.shields.io/badge/Playwright-2_journeys-123c46">
  <br>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/React_19-20232A?logo=react&logoColor=61DAFB">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white">
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white">
  <img alt="Gemini" src="https://img.shields.io/badge/Gemini-8E75B2?logo=googlegemini&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white">
</p>

<p align="center">
  <b>An AI-Powered Multi-Agent Agentic Commerce Platform</b> for buying laptops in India.<br>
  It does not try to sell you anything. It tells you whether an exact laptop fits you, and shows why.
</p>

<p align="center">
  <a href="#in-one-minute">In one minute</a> ·
  <a href="#see-it-work">See it work</a> ·
  <a href="#how-it-decides">How it decides</a> ·
  <a href="#safety-by-design">Safety by design</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#documentation">Docs</a>
</p>

---

## In one minute

1. **Say what you need.** "A laptop for coding, under ₹1,00,000, light to carry." Or fill in a form; that path needs no AI at all.
2. **See the exact laptops that fit,** down to the configuration, with the source and age of every spec and price.
3. **Get one verdict** (`BUY`, `WAIT`, `ALTERNATIVE` or `AVOID`) and a **Decision Receipt** that shows the score, the rule that decided it and what is still unknown.
4. **Check the price, then approve.** Price and stock are read again, a price that is not current is pointed out, and nothing is ordered until you approve the exact cart. Checkout is a sandbox: no money moves.
5. **Keep track after buying.** Orders, warranty and return dates (only from sources) and answers about your order sit on one dashboard.

## Why NIRNAY

Buying a laptop in India usually means juggling spec sheets, seller listings, reviews and "deals" across many tabs. NIRNAY was designed around those pain points.

| What goes wrong today | What NIRNAY does instead |
| --- | --- |
| **Specs are confusing.** "i5", "RTX 4050" and "16 GB" say little unless you know what your work needs. | You describe your work. The Intent Agent turns it into targets (memory, storage, graphics, weight, battery) and asks about anything missing. Each target is then shown as met, partly met, not met or unknown. |
| **One model name hides many configurations.** | Everything works on exact variants, such as `HP-VICTUS15-FA1317TX`, never on a family name. |
| **Prices differ by seller and go stale.** | Every price is a dated observation with a source. A price older than 30 days is marked *outdated*, and the verdict becomes `WAIT` until a current price is checked. |
| **Discounts are hard to judge.** | "Is this a good price?" compares only prices NIRNAY actually observed: the lowest offer from the last 30 days against the low of the last 90 days. With too little history, it says so. |
| **Reviews and listings are of mixed reliability.** | Nothing is scraped or made up. Every spec carries an evidence status (verified, partially verified, unverified, outdated or conflicting), and weaker evidence earns fewer points. |
| **Sales pages persuade; they don't explain.** | A Decision Receipt records your requirements, matches, compromises, risks, alternatives, sources and missing information. You can reopen it or print it later. |
| **Checkout springs surprises.** | Price and stock are read again at checkout, and a price that is not current is pointed out. Any change must be acknowledged, and one approval covers one exact cart for 15 minutes. |
| **After-sales is scattered.** | Orders, warranty and return windows live on one dashboard. When no source states a warranty, it says "unknown" instead of guessing. |

## See it work

Real screenshots of NIRNAY 1.0.0 running locally on its curated starter catalogue of five exact laptop configurations. They are cropped, not retouched.

<p align="center">
  <img src="docs/screenshots/shortlist-verdict.png" width="88%" alt="The shortlist of laptops that fit, with two picked for comparison and an ALTERNATIVE verdict below them.">
</p>
<p align="center"><sub><b>Shortlist and verdict.</b> Pick up to four laptops. The verdict is about the first pick; here it says <code>ALTERNATIVE</code> because the MacBook Air you also picked fits better.</sub></p>

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/screenshots/decision-receipt.png" alt="A Decision Receipt with the verdict, score, requirements table and score breakdown.">
      <p><sub><b>Decision Receipt.</b> Verdict, score, confidence, how fresh the price is, each requirement and every point of the score.</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/screenshots/evidence-ledger.png" alt="The evidence sources table: each claim with its value, source, check date and status.">
      <p><sub><b>Evidence ledger.</b> Each spec shows its source and status. The battery has no source yet, so it says <i>not confirmed</i>.</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/screenshots/cart.png" alt="The cart with a price check note: no shop price seen in the last 30 days.">
      <p><sub><b>Honest cart.</b> "Is this a good price?" answers from observed prices only. Here there is no shop price from the last 30 days.</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/screenshots/checkout-approve.png" alt="The order review page with a sandbox notice and an approve button.">
      <p><sub><b>You approve first.</b> Prices are read again, a price that is not current is pointed out, and the approval covers exactly this order for 15 minutes.</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/screenshots/checkout-confirmed.png" alt="The confirmation of a sandbox order with its reference.">
      <p><sub><b>Sandbox, said plainly.</b> The confirmation never pretends that a shop received an order or that money moved.</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/screenshots/order-ownership.png" alt="The order page with warranty and return status, a timeline and a question answered from the order record.">
      <p><sub><b>After the purchase.</b> Warranty and returns come only from sources, and questions are answered from the order record.</sub></p>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td width="56%" valign="top">
      <img src="docs/screenshots/dashboard.png" alt="The dashboard with receipts, cart, orders and a What you own section.">
      <p><sub><b>One dashboard.</b> Receipts, cart, orders and what you own, with the dates worth checking.</sub></p>
    </td>
    <td width="22%" valign="top">
      <img src="docs/screenshots/phone-receipt.png" alt="The Decision Receipt on a phone.">
      <p><sub><b>Receipt on a phone.</b></sub></p>
    </td>
    <td width="22%" valign="top">
      <img src="docs/screenshots/phone-dashboard.png" alt="The dashboard on a phone.">
      <p><sub><b>Dashboard on a phone.</b></sub></p>
    </td>
  </tr>
</table>

## How it decides

### Six agents, one journey

<p align="center">
  <img src="docs/readme/journey.svg" width="100%" alt="Six agents in order: Intent, Research, Decision, Shopping, Checkout and Ownership. The customer approves the cart between Shopping and Checkout.">
</p>

The agents are modules of one FastAPI application, coordinated by a LangGraph workflow. Only the agents your current step needs run, and every step is recorded. Gemini never chooses a laptop, a score or a verdict: it turns your words into a strict schema, and computed results back into words. If its text contains a number that is not in the data, a plain template answer is used instead. Details: [docs/AGENT_DESIGN.md](docs/AGENT_DESIGN.md).

### A score anyone can check

<p align="center">
  <img src="docs/readme/score.svg" width="100%" alt="Score breakdown for the HP Victus 15: requirement fit 30.0 of 40, performance 20.0 of 20, value 11.3 of 15, evidence 7.5 of 15, battery and portability 0.0 of 10, total 68.8 of 100.">
</p>

The score is plain Python: each component is a fraction from 0 to 1 multiplied by its weight. The weights start at 40, 20, 15, 15 and 10 and shift towards what you said matters, always adding up to 100.

| Component | Base weight | It changes when |
| --- | :-: | --- |
| Requirement fit | 40 | −5 if portability or battery matters most to you, −5 if your budget is fixed |
| Performance for your use | 20 | +5 for heavy work (machine learning, gaming, video editing, design), −5 if portability or battery matters most |
| Value for money | 15 | +5 if your budget is fixed |
| Evidence quality | 15 | never |
| Battery and portability | 10 | +10 if portability or battery matters most, −5 for heavy work |

### Four verdicts, fixed rules

<p align="center">
  <img src="docs/readme/verdicts.svg" width="100%" alt="Rule 1: if your pick misses a must-have, costs over 10% more than your budget or scores under 35, the verdict is ALTERNATIVE when a compared laptop avoids those problems and scores higher, otherwise AVOID. Rule 2: if another compared laptop without those problems scores 8 or more points higher, ALTERNATIVE. Rule 3: if the price is unknown or not current, the laptop is out of stock, a need is unconfirmed or the score is under 60, WAIT. Otherwise BUY.">
</p>

The rules live in [`backend/app/decision/verdict.py`](backend/app/decision/verdict.py). Confidence is high, medium or low depending on how much of the evidence holds up. The full rules are in [docs/DECISION_ENGINE.md](docs/DECISION_ENGINE.md).

### Evidence, not opinions

Every spec and price is a record in an evidence ledger: the value, its source, when it was read and a status. The status decides how much the claim counts towards *Evidence quality*.

| Status | What it means | Counts |
| --- | --- | :-: |
| verified | Confirmed by a primary source, such as the maker's own spec page, and still fresh | 100% |
| partially verified | From a third-party source only | 75% |
| unverified | No dependable source yet | 25% |
| outdated | Older than its freshness window: 30 days for prices, two years for specs | 25% |
| conflicting | Sources disagree; it also costs 3 points, up to 9 | 0% |
| missing | No record at all; listed under "Missing information" on the receipt | 0% |

## Safety by design

| Promise | How the code keeps it | Proof |
| --- | --- | --- |
| No order without your approval | An approval is a fingerprint of the exact cart. It works once and expires after 15 minutes; a changed cart needs a new one. | [`test_checkout_approval.py`](backend/tests/test_checkout_approval.py) |
| One click, one order | Each attempt carries an `Idempotency-Key`, and stock rows are locked (`FOR UPDATE`) while an order is placed. A repeated request gets the first answer back. | [`test_idempotent_orders.py`](backend/tests/test_idempotent_orders.py) |
| No real money, no false claims | The only payment provider is a sandbox, and every order, page and answer says so. | [`test_sandbox_checkout.py`](backend/tests/test_sandbox_checkout.py) |
| No card data stored | The sandbox never asks for card numbers, CVVs, UPI ids or bank details, so there is nothing to store. | [`payment_service.py`](backend/app/services/payment_service.py) |
| No invented numbers | Scores and verdicts are Python. Gemini's text is checked for numbers that are not in the data and replaced if it has any. | [`test_decision_agent.py`](backend/tests/test_decision_agent.py) |
| Your data stays yours | Every route is checked: signed out it refuses, and another customer's receipt or order is a 404. | [`test_access_control.py`](backend/tests/test_access_control.py) |
| No secrets in the browser | The Gemini key lives only in the backend, and production refuses to start with placeholder secrets. | [`test_security_hardening.py`](backend/tests/test_security_hardening.py) |

More in [SECURITY.md](SECURITY.md).

## Architecture

A modular monolith: one backend, one database, no extra moving parts. There is no Redis, Celery, vector database or microservice, because nothing here needs one yet.

```mermaid
flowchart LR
    UI["React 19 + Vite<br/>shortlist · receipts · cart · orders"]
    subgraph API["FastAPI · /api/v1"]
        R["Routes + Pydantic schemas"]
        W["LangGraph workflow<br/>six agents"]
        SV["Services<br/>catalogue · evidence · scoring<br/>cart · checkout · orders"]
    end
    DB[("PostgreSQL<br/>catalogue · evidence ledger<br/>receipts · orders")]
    G["Gemini API<br/>words only"]
    PAY["Sandbox payment provider"]
    UI -- "JSON over HTTP" --> R
    R --> W
    R --> SV
    W --> SV
    SV -- "SQLAlchemy" --> DB
    W -. "checked text" .-> G
    SV --> PAY
    classDef box fill:#ffffff,stroke:#123c46,color:#14181c
    classDef outside fill:#f3f4f5,stroke:#7a838d,color:#14181c,stroke-dasharray:4 3
    class UI,R,W,SV,DB box
    class G,PAY outside
    style API fill:#eef3f4,stroke:#123c46,color:#123c46
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/API.md](docs/API.md).

## Quick start

### With Docker

```bash
cp backend/.env.example backend/.env      # set JWT_SECRET_KEY, and GEMINI_API_KEY if you have one
docker compose --profile app up --build   # http://localhost:8080
docker compose exec api python -m app.seed.load_catalogue
```

Without a Gemini key the whole journey still works through the requirements form. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) before putting it on a server.

### By hand

You need PostgreSQL 14+, Python 3.11+ and Node.js 20+. `docker compose up -d db` starts a database with `nirnay` and `nirnay_test` already created.

```bash
# Backend: http://localhost:8000/api/v1/health
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
python -m app.seed.load_catalogue  # safe to run more than once
uvicorn app.main:app --reload
```

```bash
# Frontend: http://localhost:5173
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

### Environment variables

Real `.env` files are git-ignored; copy the examples and fill them in.

| Variable | Where | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | backend | PostgreSQL connection string |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | backend | Access tokens |
| `CORS_ORIGINS` | backend | Allowed frontend origins |
| `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS` | backend | Gemini client (backend only) |
| `CATALOGUE_ADMIN_KEY` | backend | Turns on catalogue editing through the API (empty: off) |
| `VITE_API_BASE_URL` | frontend | Backend API base URL |

### About the catalogue data

The starter catalogue in `backend/app/seed/laptops.json` is deliberately small: five exact configurations from Apple, Lenovo and HP. Every value comes from a named source with the date it was read: Apple's and Lenovo's own spec pages, and a third-party listing for HP, marked *partially verified*. Values no source confirmed, such as the Lenovo battery size, are left empty with a note. The prices in it are more than 30 days old, so they are marked *outdated* and never shown as today's price. Availability has not been checked, so it is *unknown*.

## Tests

| Suite | Tests | Run it |
| --- | :-: | --- |
| Backend (pytest, against PostgreSQL) | 242 | `cd backend && pytest` |
| Frontend (Vitest + Testing Library) | 32 | `cd frontend && npm test` |
| End to end (Playwright, desktop and phone) | 2 | `cd frontend && npm run e2e` (see [frontend/e2e/README.md](frontend/e2e/README.md)) |

What each suite covers is in [docs/TESTING.md](docs/TESTING.md).

## Tech stack

| Area | Technology |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy 2 (SQL access), Alembic |
| Frontend | React 19, Vite, React Router, JavaScript, HTML, CSS |
| Database | PostgreSQL |
| AI | Google Gemini API, LangChain, LangGraph |
| Quality | pytest, Vitest, Testing Library, Playwright, oxlint |
| Delivery | Docker, Docker Compose, nginx |

## Project structure

```
backend/
  app/
    agents/       the six agents and their prompts
    workflow/     LangGraph state and nodes that coordinate the agents
    decision/     comparison, scoring and verdict rules (plain Python)
    services/     catalogue, evidence, research, cart, checkout, orders, ownership
    api/routes/   HTTP endpoints under /api/v1
    models/       SQLAlchemy tables
    schemas/      Pydantic request and response models
    llm/          Gemini client and its errors
    seed/         curated laptop catalogue and its loader
  migrations/     Alembic migrations
  tests/          pytest suite
frontend/
  src/            React pages, components and API services
  e2e/            Playwright journeys
docs/             architecture, agents, decision engine, API, testing, deployment, development log
specs/            Spec Kit feature specifications
```

## Documentation

Features were specified with [Spec Kit](https://github.com/github/spec-kit) under `specs/`, guided by the project constitution in `.specify/memory/constitution.md`. Product and design direction live in [PRODUCT.md](PRODUCT.md) and [DESIGN.md](DESIGN.md).

| Read | For |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | How the pieces fit |
| [Agent design](docs/AGENT_DESIGN.md) | What each agent may and may not do |
| [Decision engine](docs/DECISION_ENGINE.md) | Scoring and verdict rules in full |
| [API](docs/API.md) | Every endpoint |
| [Testing](docs/TESTING.md) | What the suites cover |
| [Deployment](docs/DEPLOYMENT.md) | Running it on a server |
| [Security](SECURITY.md) | Threats and protections |
| [Changelog](CHANGELOG.md) · [Development log](docs/DEVELOPMENT_LOG.md) | How it was built, commit by commit |

## Honesty rules

- No invented specifications, prices, reviews, sources, warranties or orders.
- Missing or conflicting evidence is shown, never hidden or counted as positive.
- No order or payment happens without explicit customer approval.
- A sandbox checkout is never presented as a real purchase, and raw card data is never stored.

<p align="center"><br><b>NIRNAY</b> · Don't just buy. Know why.</p>
