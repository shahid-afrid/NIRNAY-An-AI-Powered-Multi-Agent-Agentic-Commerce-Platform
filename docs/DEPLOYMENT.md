# Deployment

NIRNAY is three pieces: PostgreSQL, the FastAPI API and the React app served by nginx, which also
forwards `/api` to the API so the browser talks to one origin.

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| P[Your TLS proxy]
    P --> W[web: nginx<br/>React app + /api proxy]
    W -->|/api/v1| A[api: FastAPI + Uvicorn]
    A --> D[(db: PostgreSQL 16)]
    A -.->|optional| G[Gemini API]
```

## Run the whole app with Docker

```bash
cp backend/.env.example backend/.env
# Edit backend/.env: set JWT_SECRET_KEY (python -c "import secrets; print(secrets.token_urlsafe(48))")
# and, for written explanations, GEMINI_API_KEY.
docker compose --profile app up --build
```

Open http://localhost:8080. The API container runs `alembic upgrade head` before it starts. Load
the starter catalogue once:

```bash
docker compose exec api python -m app.seed.load_catalogue
```

Without `GEMINI_API_KEY` everything works except reading free text and the written summaries:
customers fill in the requirements form instead, and explanations come from templates.

## Settings

| Variable | Needed | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | yes | `postgresql+psycopg://user:password@host:5432/nirnay` (set by compose) |
| `JWT_SECRET_KEY` | yes | At least 32 random characters. Production refuses the sample values |
| `APP_ENV` | no | `production` in compose; turns on the secret check |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | Token lifetime, default 60 |
| `CORS_ORIGINS` | no | Comma-separated origins allowed to call the API directly |
| `GEMINI_API_KEY` | no | Enables free-text requirements and written explanations |
| `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS` | no | Model name and timeout |
| `CATALOGUE_ADMIN_KEY` | no | Turns on catalogue editing through the API |
| `LOG_LEVEL` | no | `INFO` by default |

`VITE_API_BASE_URL` is a build argument of the web image (default `/api/v1`, same origin).

## Before going live

1. Put a TLS-terminating proxy in front of port 8080 and redirect HTTP to HTTPS.
2. Change the database password in `docker-compose.yml` and `DATABASE_URL`, and stop publishing
   port 5432.
3. Keep the sign-in rate limit (see `frontend/nginx.conf`) or an equivalent.
4. Back up the `nirnay-pgdata` volume.
5. Checkout stays a sandbox. Every order and payment is labelled as such, and no money moves.

See [SECURITY.md](../SECURITY.md) for what the code protects and what it does not.
