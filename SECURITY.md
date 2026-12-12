# Security

NIRNAY handles accounts, shopping history and (sandbox) orders. This page says what is protected,
how, and what a deployment still has to provide.

## Reporting a problem

Please do not open a public issue for a vulnerability. Email the maintainers through the contact
on the repository owner's GitHub profile with the steps to reproduce it, and give us a reasonable
time to fix it before you publish anything.

## What the code does

| Area | Protection |
| --- | --- |
| Passwords | bcrypt with a per-password salt; never logged or returned |
| Sessions | Signed JWT access tokens that expire (60 minutes by default). Production refuses to start with a missing, short or sample `JWT_SECRET_KEY` |
| Access | Every customer route needs a token, and a customer's sessions, receipts, cart, approvals and orders are invisible to everyone else (a `404`, not a `403`, so ids cannot be probed). Tests check this for every route in the OpenAPI schema |
| Catalogue changes | Need the `X-Admin-Key` header, compared in constant time; with no key configured, writes are off |
| Payments | Sandbox only. No card number, CVV, UPI id or bank detail is ever asked for, stored or logged; a test fails if such a column appears |
| Orders | Placed only after the customer approves the exact summary (single use, 15 minutes); stock is taken under row locks; an `Idempotency-Key` stops a retry from charging twice |
| AI | The Gemini key stays on the server. Generated text never sets a number: explanations and answers that add a figure not in the facts are replaced |
| Input | Every request body is validated by Pydantic; queries go through SQLAlchemy, never string-built SQL |
| Responses | `nosniff`, `X-Frame-Options: DENY`, `no-referrer`, `Cache-Control: no-store` and a restrictive CSP on the API; CORS allows only the configured origins |
| Secrets | `.env` files are ignored by Git and kept out of Docker images |

## What a deployment must add

- **HTTPS** in front of everything. The bundled nginx listens on plain HTTP for local use.
- **Rate limits** on sign-in. The bundled nginx allows 10 requests a minute per address to
  `/api/v1/auth/` (burst 5); keep an equivalent limit if you use another proxy.
- **Real secrets**: a random `JWT_SECRET_KEY` of at least 32 characters, a strong database
  password (the compose file's `nirnay`/`nirnay` is for local use only) and, if catalogue editing
  is needed, a random `CATALOGUE_ADMIN_KEY`.
- **Backups** of the PostgreSQL volume.

## Known limits

- Tokens are bearer tokens kept in the browser's local storage; there is no refresh token or
  server-side revocation yet, so keep the expiry short.
- Sign-in rate limiting lives in the proxy, not in the API.
- There is no real payment provider. Adding one needs its test mode first, webhooks verified by
  signature and the same approval and idempotency rules.
