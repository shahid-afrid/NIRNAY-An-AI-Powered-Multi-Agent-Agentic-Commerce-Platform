# API

Base path: `/api/v1`. Authenticated endpoints (added later) will require a bearer access token.
CORS allows the origins listed in `CORS_ORIGINS`. Interactive docs are served by FastAPI at `/docs` while the backend runs.

## Health

`GET /api/v1/health` (no authentication)

```json
{"status": "ok", "service": "NIRNAY", "environment": "development"}
```

`GET /api/v1/health/db` (no authentication): `200 {"status": "ok", "database": "connected"}`,
or `503 {"status": "unavailable", "database": "unreachable"}` when PostgreSQL cannot be reached.
