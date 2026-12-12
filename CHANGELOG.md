# Changelog

All notable changes to NIRNAY. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versions follow [Semantic Versioning](https://semver.org/).

## 1.0.0

Released with commit 48 of the development log; `git log` has its date.

The first release: a customer can go from "I need a laptop" to a decision with its reasons, a
sandbox order and a dashboard of what they own, with every fact traceable to a source.

### Added

- **Accounts**: registration, sign-in with expiring access tokens, protected pages and a dashboard.
- **Catalogue and evidence**: exact laptop configurations with every specification and price tied
  to an evidence record (source, retrieval time, verification status). Missing, conflicting and
  outdated facts are shown as such. A small curated starter catalogue of five configurations.
- **Intent Agent**: turns a customer's own words into structured requirements with Gemini,
  keeps anything not stated as "not stated", asks for missing essentials, and lets the customer
  correct every field. A form starts a session without AI.
- **Research Agent**: finds the configurations that fit, says how many were left out and why,
  and summarises the evidence when Gemini is available.
- **Comparison and scoring**: deterministic checks against each requirement and a 100-point score
  (fit, performance, value, evidence, battery and portability) whose weights follow the
  customer's priorities. Missing data scores nothing and is listed.
- **Decision Agent**: BUY, WAIT, ALTERNATIVE or AVOID from fixed rules with a confidence level.
  Gemini only words the explanation, and an explanation that adds a figure or contradicts the
  verdict is replaced by a template.
- **Decision receipts**: each verdict saved with requirements, checks, score, risks,
  alternatives and sources, printable, and showing what changed in the catalogue since.
- **LangGraph workflow**: the six agents (Intent, Research, Decision, Shopping, Checkout,
  Ownership) run as one journey that only goes as far as the customer's goal, with every step
  recorded.
- **Cart and Shopping Agent**: an honest price check against observed offers ("good price",
  "above the recent low" or "not enough history"), quantity limits and price changes since
  adding.
- **Sandbox checkout**: a summary revalidated at review time that points out any price on record
  that is not current, explicit approval of that exact summary (single use, 15 minutes), stock
  taken under row locks, a sandbox payment that stores no card or bank details, and idempotent
  order placement.
- **Ownership**: order history, an order page with warranty and return dates only from sources,
  a timeline, answers to questions about an order, and an ownership dashboard of dates coming up
  and gaps to check.
- **Quality and delivery**: backend, access-control, frontend and Playwright end-to-end tests;
  security headers and a production secret check; Dockerfiles, a compose profile for the whole
  app, and security, deployment and testing guides.

### Not included

- Real payments: checkout is a sandbox and says so on every page. No money moves.
- Live prices: catalogue prices are dated observations, not today's prices.
