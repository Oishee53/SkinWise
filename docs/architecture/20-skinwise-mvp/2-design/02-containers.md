# Containers (runtime view)

This is the Docker plan for Phase 5.

| Service | Image base | Port on your machine | Depends on | Volume | Healthcheck |
|---|---|---|---|---|---|
| `web` | `node:22-slim` (Vite dev server) | `127.0.0.1:5173` | `api` healthy | `src` and `index.html` mounted | HTTP GET `/` |
| `api` | `python:3.12-slim` (uvicorn) | none | `db` healthy | source mounted | HTTP GET `/api/health` |
| `db` | `postgres:16` | none | | `pgdata` | `pg_isready` |
| `api-test` | backend `test` stage | none | `db` healthy | | profile `test` |
| `web-test` | frontend `test` stage | none | | | profile `test` |
| `e2e` | built from `e2e/Dockerfile` (Playwright image, pinned); reaches web as `skinwise-web` | none | `web`, `api` | | profile `e2e` |

- The browser talks only to `web`; `web` forwards `/api` to `http://api:8000`.
- Tests use a separate database name so they never touch your data.
- `make e2e` runs as a separate Compose project with an override file that forces `LLM_PROVIDER=fake`, `PRODUCT_SOURCE=fake`, an empty API key, `ENABLE_TEST_TOOLS=true` and a test database, whatever `.env` says. It runs J7 on the empty catalogue first, then seeds the fake products and runs the rest. For your own walk-through (D-13) set `ENABLE_TEST_TOOLS=true` in `.env`; it is `false` by default. `api-test` forces the same.
- The `api` container runs database migrations and loads reference data before the server starts. `/api/health` checks the database and schema version.
- An unknown value for a mode variable stops startup. In fake mode every screen shows a "demo data" banner.
- Both Dockerfiles have stages `base`, `deps`, `dev`, `test` and run as a non-root user.
- No cache or worker container in version 1.

## Environment variables (`.env.example`)

| Variable | Example | Used by | Secret |
|---|---|---|---|
| `POSTGRES_PASSWORD` | `change-me` (letters and digits only; run `make reset` after changing it) | db, api | yes |
| `DATABASE_URL` | built by Compose from `POSTGRES_PASSWORD`; not set in `.env` | api | yes |
| `ANTHROPIC_API_KEY` | empty | api | **yes** |
| `LLM_PROVIDER` | `fake` or `claude` | api | no |
| `LLM_MODEL` | `claude-opus-5-5` | api | no |
| `PRODUCT_SOURCE` | `fake` or `skinnora` | api | no |
| `SCRAPE_USER_AGENT` | `SkinWisePrototype/0.1` | api | no |
| `SCRAPE_MIN_INTERVAL_SECONDS` | `1` | api | no |
| `AI_DAILY_CALL_LIMIT` | `200` | api | no |
| `ENABLE_TEST_TOOLS` | `false` | api | no |

The defaults are `fake`, so the project runs and tests pass with no key and no internet access to the shop.

The real AI needs a Claude API key from the Claude Console (paid, separate from a claude.ai subscription). The owner sets a monthly spend limit there (suggested $50), creates the key and puts it in `.env`. It is never pasted into chat or committed. Needed from slice 4d.

## Commands

| Command | Does |
|---|---|
| `make up` | Build and start the stack |
| `make test` | Lint, types, backend and frontend tests |
| `make e2e` | Browser journeys |
| `make seed` | Fill and refresh the product catalogue; run at least once a week (the ingredient table is loaded at startup) |
| `make shell`, `make logs`, `make reset` | Shell, logs, wipe data |
