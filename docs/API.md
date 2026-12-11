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
