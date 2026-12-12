# Development log

Each roadmap item becomes one real commit after it is implemented and checked. Hashes and
times are filled from `git log` after the commit exists; timestamps are never edited.

A commit cannot contain its own hash, so each row's hash and time are filled in by the following commit.

| # | Phase | Planned commit | Status | Completed (UTC) | Hash |
| --- | --- | --- | --- | --- | --- |
| 01 | Foundation | chore: initialize NIRNAY project structure | Done | 2026-12-11 17:12 | dbdd3c6 |
| 02 | Foundation | feat: configure FastAPI backend foundation | Done | 2026-12-11 17:22 | 9a5a20a |
| 03 | Foundation | feat: initialize React frontend | Done | 2026-12-11 17:56 | 182a78f |
| 04 | Foundation | feat: connect frontend to backend health check | Done | 2026-12-11 18:31 | e03496a |
| 05 | Database | feat: integrate PostgreSQL database | Done | 2026-12-11 19:07 | dffd03f |
| 06 | Database | feat: add core database models | Done | 2026-12-11 19:42 | b6da1e8 |
| 07 | Database | feat: configure Alembic migrations | Done | 2026-12-11 20:17 | 095c262 |
| 08 | Database | refactor: add repository and service layers | Done | 2026-12-11 20:52 | bf2237a |
| 09 | Auth | feat: implement user registration | Done | 2026-12-11 21:27 | 57b1704 |
| 10 | Auth | feat: implement login and access tokens | Done | 2026-12-11 22:02 | 28c76ae |
| 11 | Auth | feat: add frontend authentication pages | Done | 2026-12-11 22:37 | d6eae01 |
| 12 | Auth | feat: build protected user dashboard | Done | 2026-12-11 23:12 | 661dd2b |
| 13 | Catalogue | feat: complete product and variant models | Done | 2026-12-11 23:47 | 733d578 |
| 14 | Catalogue | feat: add product catalogue APIs | Done | 2026-12-12 00:22 | 8bd3013 |
| 15 | Catalogue | feat: add curated laptop catalogue | Done | 2026-12-12 00:57 | b248cc3 |
| 16 | Catalogue | feat: implement evidence ledger | Done | 2026-12-12 01:32 | 3831e0d |
| 17 | AI | feat: integrate Gemini client | Done | 2026-12-12 02:07 | fa638cb |
| 18 | AI | feat: add agent prompt management | Done | 2026-12-12 02:42 | d766ac1 |
| 19 | AI | feat: build intent agent | Done | 2026-12-12 03:17 | 76d43ef |
| 20 | AI | feat: build requirement collection interface | Done | 2026-12-12 03:52 | a1b6797 |
| 21 | Decision | feat: implement product research service | Done | 2026-12-12 04:27 | 57078b0 |
| 22 | Decision | feat: build research agent | Done | 2026-12-12 05:02 | 3d3bd96 |
| 23 | Decision | feat: implement product comparison engine | Done | 2026-12-12 05:37 | 76248c0 |
| 24 | Decision | feat: implement decision scoring engine | Done | 2026-12-12 06:12 | 7a66f3a |
| 25 | Decision | feat: build decision agent | Done | 2026-12-12 06:47 | 65070e6 |
| 26 | Decision | feat: generate and store decision receipts | Done | 2026-12-12 07:22 | d1cef12 |
| 27 | LangGraph | feat: add LangGraph foundation and shared state | Done | 2026-12-12 07:57 | fe2db11 |
| 28 | LangGraph | feat: connect intent and research workflow | Done | 2026-12-12 09:03 | ad02584 |
| 29 | LangGraph | feat: add decision workflow routing | Done | 2026-12-12 09:38 | 9696925 |
| 30 | LangGraph | feat: integrate shopping workflow | Done | 2026-12-12 10:13 | df5e0e7 |
| 31 | LangGraph | feat: integrate checkout and ownership workflow | Done | 2026-12-12 10:48 | 2754854 |
| 32 | LangGraph | feat: complete agentic journey with execution tracking | Done | 2026-12-12 11:23 | 5ed0ac2 |
| 33 | Cart | feat: build shopping agent operations | Done | 2026-12-12 11:58 | f055e68 |
| 34 | Cart | feat: add cart APIs | Done | 2026-12-12 12:33 | 6a2f4b5 |
| 35 | Cart | feat: build cart frontend | Done | 2026-12-12 13:08 | 800da48 |
| 36 | Cart | feat: add transactional inventory validation | Done | 2026-12-12 13:43 | a72aebd |
| 37 | Checkout | feat: add checkout summary with revalidation | Done | 2026-12-12 14:18 | a5aad17 |
| 38 | Checkout | feat: require explicit customer approval | Done | 2026-12-12 14:53 | da9f7d4 |
| 39 | Checkout | feat: implement sandbox checkout | Done | 2026-12-12 15:28 | e475e82 |
| 40 | Checkout | feat: add idempotent order management | Done | 2026-12-12 16:03 | 269b91f |
| 41 | Ownership | feat: build ownership agent | Done | 2026-12-12 16:38 | c4c1c55 |
| 42 | Ownership | feat: add order history | Done | 2026-12-12 17:13 | e94f35a |
| 43 | Ownership | feat: build ownership dashboard | Done | 2026-12-12 17:48 | 6495edb |
| 44 | Delivery | feat: complete frontend integration | Done | 2026-12-12 18:23 | d408982 |
| 45 | Delivery | test: validate backend and API behaviour | Done | 2026-12-12 18:58 | 81ea365 |
| 46 | Delivery | test: verify frontend and end-to-end journeys | Done | 2026-12-12 19:33 | ce9236f |
| 47 | Delivery | docs: security review and deployment preparation | Done | 2026-12-12 20:08 | 3aa9c94 |
| 48 | Delivery | chore: final integration and release | Done | 2026-12-12 20:43 | 443961b |
| 49 | Delivery | docs: add visual README | Done | see git log | see git log |

## Notes

- Commit 01: repository was empty when inspected; structure, README, `.gitignore`,
  environment examples and documentation skeletons added. Checks: file listing, `.env` ignore
  test, Python package import check.
- Commit 02: settings (pydantic-settings), logging, `/api/v1/health`, API router. Checks: pytest (4 passed), uvicorn started and `curl /api/v1/health` returned ok.
- Commit 03: React + Vite frontend, layout, landing page. Checks: `npm run build` succeeded, `oxlint` clean, dev server served the page.
- Commit 04: CORS, frontend API client, header service status with retry. Checks: pytest (6 passed incl. CORS tests), CORS preflight from localhost:5173 allowed, `npm run build` and lint clean.
- Commit 05: SQLAlchemy + psycopg connection, `/api/v1/health/db`, docker-compose PostgreSQL. Checks: pytest (9 passed) against a real PostgreSQL 16 test database.
- Commit 06: core models with constraints. Checks: pytest (14 passed), constraint tests run on PostgreSQL (lower-case email, evidence status, cart duplicates and zero quantity, positive price).
- Commit 07: Alembic with initial schema migration. Checks: `alembic upgrade head` on the dev database created all 10 tables; pytest (16 passed) incl. upgrade, `alembic check` and downgrade.
- Commit 08: repositories, transaction helper, consistent error handling. Checks: pytest (22 passed) incl. error-shape tests and rollback test on PostgreSQL.
- Commit 09: `POST /auth/register` with bcrypt hashing and validation. Checks: pytest (26 passed) incl. duplicate email, weak password and hashing tests.
- Commit 10: login, JWT access tokens, protected `/auth/me`. Checks: pytest (33 passed) incl. expired, tampered and orphaned token tests.
- Commit 11: React Router, auth context, login and register pages, logout. Checks: Vitest (4 passed: login and logout, wrong password, field errors, rejected stored token), build and lint clean.
- Commit 12: dashboard summary API, protected dashboard, design direction (Unslop, Impeccable, UI UX Pro Max checks), Spec Kit constitution and accounts spec. Checks: pytest (36 passed), Vitest (7 passed), build and lint clean, rendered at 1440px and 390px in Chrome: register error, register, dashboard.
- Commit 13: variant specifications, price history table, spec validation, migration with check constraints. Checks: pytest (41 passed), `alembic upgrade`, `downgrade -1`, `upgrade` and `alembic check` on PostgreSQL.
- Commit 14: catalogue search, filters, pagination, exact variant lookup, admin-key protected writes. Checks: pytest (49 passed) incl. filter, pagination, GPU and permission tests.
- Commit 15: curated catalogue (3 products, 5 exact variants) with per-claim sources, loader script. Checks: pytest (54 passed) incl. evidence coverage, idempotency, outdated price and conflict tests; loaded into the dev database and listed through the API.
- Commit 16: evidence ledger service and endpoints. Checks: pytest (60 passed) incl. conflict, freshness, weakest-status and API tests; ledger read for a seeded Lenovo variant through the running API.
- Commit 17: Gemini client (google-genai), structured output validation, error mapping, `/health/ai`. Checks: pytest (66 passed); client tests use a fake SDK, so no live Gemini call was made (no API key in the build environment).
- Commit 18: versioned prompts per agent, strict output schemas, number-grounding check. Checks: pytest (71 passed).
- Commit 19: Intent Agent, budget grounding, sessions and requirement snapshots, `POST /assistant/intent`. Checks: pytest (80 passed); agent tests use a scripted model (no live Gemini call); API tests cover session continuation, ownership, timeout and missing key.
- Commit 20: requirement collection screen, session read and correction endpoints. Checks: pytest (83 passed), Vitest (10 passed), build and lint clean, screen rendered in Chrome at 1440px and 390px with a mocked API response.
- Commit 21: catalogue research service with price fit, exclusions and evidence per candidate; research spec. Checks: pytest (88 passed) incl. budget stretch, exclusion, missing-data and evidence tests.
- Commit 22: Research Agent with optional grounded summary, research endpoint. Checks: pytest (93 passed) incl. rejected ungrounded summary, AI failure and no-Gemini paths; scripted model, no live Gemini call.
- Commit 23: deterministic comparison engine, requirement targets, saved comparisons, compare endpoint. Checks: pytest (99 passed) incl. customer-dependent targets, unknown-never-met, stretch budget and API validation.
- Commit 24: deterministic scoring engine (5 weighted components, limitations, missing evidence), scores in compare results. Checks: pytest (107 passed) incl. reproducibility, missing-data-scores-zero, over-budget value, student vs gamer ranking.
- Commit 25: Decision Agent with rule-based verdicts (BUY/WAIT/ALTERNATIVE/AVOID), confidence, grounded explanations with template fallback, decide endpoint. Checks: pytest (117 passed) incl. each verdict, outdated price gives WAIT, contradicting or invented explanations replaced.
- Commit 26: Decision Receipts saved with each verdict (snapshot incl. evidence sources), receipts list and detail pages, changes-since on revisit, print view, plain spec names. Checks: pytest (120 passed), Vitest (15 passed), lint and build clean; receipt page checked in Chrome at 1440px and 390px with a real receipt from the seed catalogue.
- Commit 27: LangGraph foundation: JourneyState, goal-based routing (decide / buy / track), step recording, error handling. Checks: pytest (128 passed) incl. only-needed agents run, no repeated stages, stop for approval, errors not leaked.
- Commit 28: Intent and Research workflow nodes and the journey endpoint (steps, awaiting, errors). Checks: pytest (133 passed) incl. one-message journey, follow-up then resume, nothing-fits, no-Gemini error.
- Commit 29: Decision node in the workflow, top-match selection, verdict-based next actions. Checks: pytest (134 passed) incl. full intent-research-decision journey and customer-chosen laptop giving ALTERNATIVE.
- Commit 30: Shopping node with verdict gate, idempotent cart add with price-at-add and receipt link, migration. Checks: pytest (138 passed) incl. BUY to cart, WAIT needs confirmation, no duplicates, out of stock refused.
- Commit 31: Checkout node (revalidated prices and stock, blockers, stops for approval, sandbox label) and Ownership node for tracking. Checks: pytest (143 passed) incl. no order without approval, price-change notice, blockers, orders private to their owner.
- Commit 32: agent_execution_logs table and migration, steps saved per run, session activity endpoint. Checks: pytest (146 passed) incl. steps recorded in order, failures recorded with code, activity private to its owner.
- Commit 33: Shopping Agent: cart operations and price insight (best recent offer, 90-day low, deal status). Checks: pytest (152 passed) incl. stale offers ignored, above-recent-low called out, too-little-history, quantity limits, other customers' carts untouchable.
- Commit 34: cart REST endpoints and per-item price check. Checks: pytest (155 passed) incl. idempotent add, quantity limits, removal, out-of-stock 409, auth required.
- Commit 35: cart page (price change since added, deal check, quantity, remove, unchecked-price warning), nav link, phone header on two rows. Checks: Vitest (19 passed), lint and build clean, cart checked in Chrome at 1440px and 390px.
- Commit 36: sandbox store stock with SELECT ... FOR UPDATE row locking, cart and checkout stock checks, seeded sandbox stock, admin stock endpoint, migration. Checks: pytest (161 passed) incl. a two-session race where only one buyer gets the last unit; migration upgrade, downgrade and alembic check.
- Commit 37: checkout summary endpoint (revalidation, acknowledgement flag, fingerprint) and order review page. Checks: pytest (163 passed), Vitest (21 passed), lint and build clean, review page checked in Chrome at 1440px and 390px.
- Commit 38: checkout approvals (explicit yes, fingerprint match, acknowledgement of price changes, 15-minute expiry) and the approval step in the UI, migration. Checks: pytest (167 passed), Vitest (23 passed), lint clean, approval panel checked in Chrome.
- Commit 39: sandbox payment provider, payments table, order placement with stock, approval and cart handling, pay step in the UI, migration. Checks: pytest (174 passed) incl. decline keeps stock and cart, approval single use, expiry, double click places one order; Vitest (24 passed).
- Commit 40: Idempotency-Key on order placement (same key and approval replays the first order with 200 and Idempotent-Replayed, no second charge or stock change; a key reused for another approval is refused), per-attempt keys in the pay step that survive only a dropped connection, API docs. Checks: pytest (179 passed) incl. two simultaneous requests with one key make one order; Vitest (25 passed) incl. a retry after a lost connection reuses its key.
- Commit 41: Ownership Agent (warranty and return window only from evidence records: unknown without a source, conflicting sources listed without a date, unverified ones flagged; counted from the order date), order timeline, grounded answers to ownership questions with template fallback, ownership endpoints, track journey returns these records, docs. Checks: pytest (189 passed) incl. calendar month maths, no-source and conflicting cases, invented numbers and "delivered" claims on sandbox orders rejected, another customer's order is 404.
- Commit 42: order history API (own orders and declined attempts, newest first; order detail with prices paid and sandbox payment), Orders page and order page (status, warranty and return cards from sources with unknowns shown as unknown, timeline, ask-about-this-order with suggested questions), Orders nav link, phone header keeps Log out on the brand row so nothing overflows at 360px, docs. Checks: pytest (191 passed) incl. orders are private and 401 without sign-in; Vitest (30 passed) incl. declined attempts labelled apart, no questions offered for a declined attempt.
- Commit 43: ownership dashboard (GET /ownership: laptops from confirmed orders with their cover, warranty and return dates coming up soonest first with a "soon" flag, and gaps no source answers to check on the invoice), "What you own" section on the dashboard with sandbox note, Orders link in the dashboard ledger, docs. Checks: pytest (195 passed) incl. dates sorted soonest first, ended periods drop out, declined attempts add nothing; Vitest (31 passed).
- Commit 44: the assistant page runs the whole journey: start from free text or from a form without AI (POST /assistant/sessions; offered automatically when Gemini is unavailable), find laptops with what was left out and why, pick up to 4, a rule-based verdict with its score, confidence and source of the wording, a link to the decision receipt and add to cart with that receipt; readable spec names; clearer wording for unknown checks; docs. Checks: pytest (198 passed) incl. a form-started session researches without AI; Vitest (32 passed); a real browser run against the dev database (form, 3 laptops found, WAIT 69/100, receipt and cart buttons).
- Commit 45: access control tests over the whole API (every customer route in the OpenAPI schema needs a token, catalogue changes need the admin key, forged tokens refused, another customer's session, cart item, approval, order and ownership record are all 404, malformed input gets the usual error shape), docs/TESTING.md. Checks: pytest (232 passed).
- Commit 46: Playwright end-to-end journey at desktop and phone sizes (sign up, form requirements, find laptops, verdict, cart, approve and pay in the sandbox, order page, ownership dashboard) against the real backend on a freshly seeded database; e2e guide; fix found by it: CORS now allows the Idempotency-Key header (and exposes Idempotent-Replayed), with a preflight test. Checks: Playwright (2 passed: desktop, phone); pytest (233 passed); Vitest (32 passed).
- Commit 47: security hardening (production refuses sample JWT secrets; nosniff, DENY framing, no-referrer, no-store and a strict CSP on API responses), Dockerfiles for the API (non-root, migrations on start, health check) and the web app (nginx serving the build, /api proxy, sign-in rate limit, CSP), compose profile for the whole app, SECURITY.md and docs/DEPLOYMENT.md, removed an unused CHECKOUT_MODE setting from the env example. Checks: pytest (239 passed) incl. headers and the secret check; Vitest (32 passed); Playwright journey (2 passed) with the hardened API; docker compose config validated and nginx config parsed. Images not built here: no Docker daemon in this environment.
- Commit 48: release 1.0.0 (version in the API, the health endpoint and the web app), CHANGELOG.md, README status, features, Docker quick start and links to the testing, deployment and security guides; removed the CHECKOUT_MODE row from the README's settings table; the dashboard header wraps on narrow phones so a long name no longer pushes the button off screen; checkout calls its price column "Price on record" and points out a price on record that is not current (more than 30 days old, unconfirmed, disputed or unsourced); the shortlist shows the score with one decimal, as the receipt does. Checks: pytest (242 passed); Vitest (32 passed); Playwright journeys (2 passed); lint and build clean.
- Commit 49: visual README: banner, six-agent journey, score breakdown and verdict rules drawn as SVG; real desktop and phone screenshots of the running app; customer pain points and how NIRNAY answers them; safety by design linked to the tests that prove it; architecture diagram, quick start, test counts, stack and structure. Checks: README rendered locally with GitHub's light and dark styles; the Mermaid diagram parses; every image path resolves.
