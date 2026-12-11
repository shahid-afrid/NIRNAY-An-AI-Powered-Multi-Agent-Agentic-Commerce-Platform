# NIRNAY Constitution

## Core Principles

### I. Evidence before opinion
Every product claim shown to a customer (specification, price, availability, warranty, return
policy) comes from a stored evidence record with its source, retrieval time and verification
status. Missing, conflicting or outdated evidence is shown as such and is never counted in a
product's favour. Nothing is invented: no specifications, prices, reviews, source URLs, merchants
or order confirmations.

### II. Deterministic numbers, generated words
Scores, comparisons, totals, stock and prices are computed by tested Python code. The language
model (Gemini) may extract requirements and explain computed results; it never produces a number
or a specification that the deterministic layer did not supply.

### III. The customer stays in control
Agents research and recommend. Adding to cart, checkout and payment happen only after an explicit
customer action. Checkout is a clearly labelled sandbox until a real provider is configured, and
raw card data is never stored.

### IV. Tested, working increments
Each roadmap step is one small commit that leaves the application runnable. Business logic has
unit tests, endpoints have API tests, database behaviour is tested on PostgreSQL, and a test is
only reported as passing after it ran. Test results are never invented.

### V. Simple modular monolith
FastAPI + PostgreSQL + React in one repository. Routes stay thin, services hold rules,
repositories hold queries. New infrastructure (queues, caches, vector stores, services) needs a
written requirement first.

## Security and privacy

Passwords are hashed with bcrypt; access tokens are signed and expire. Users can only read their
own carts, orders and receipts. Secrets live in environment variables, never in the frontend or
in git. Errors shown to users never include internal details.

## Development workflow

Features are described with Spec Kit (`specs/NNN-name/spec.md`) before they are built. Progress,
commit hashes and real completion times are recorded in `docs/DEVELOPMENT_LOG.md`. Commit
timestamps are never rewritten.

## Governance

This constitution overrides convenience. A change to it is made in its own commit with the reason
in the message, and the version below is bumped.

**Version**: 1.0.0 | **Ratified**: 2026-12-11 | **Last Amended**: 2026-12-11
