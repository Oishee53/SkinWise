# Slice 1: Docker walking skeleton

The smallest thing that runs in Docker and passes one test of each kind. It proves the setup before any real feature.

## Before it starts (you)

- Move the repo into WSL: `~/projects/skinwise` (not under `/mnt/c`).
- Nothing else. This slice creates `.env.example`; copy it to `.env` before the first `make up`. Leave the AI key empty, because slice 1 needs no key.

## Behaviour

1. `make up` builds and starts `web`, `api` and `db`. All three report healthy.
2. Opening `http://127.0.0.1:5173` shows a page. The page asks `/api/health` through the web proxy and shows "ok" and the database schema version.
3. If the API or database is down, the page shows a plain error, not a blank screen.
4. `make test` runs lint, types, one backend test set and one frontend test set, each in a container.
5. `make e2e` runs one browser test against the stack with fake providers.
6. The API container runs the database migration at start and refuses to start if a mode variable has an unknown value.

## Files it may touch

```
compose.yaml  compose.e2e.yaml  Makefile  .env.example  .dockerignore  .gitignore
backend/Dockerfile  backend/pyproject.toml  backend/alembic.ini  backend/alembic/ (first, empty migration)
backend/app/main.py  backend/app/config.py  backend/app/db.py
backend/app/api/health.py  backend/app/api/errors.py
backend/tests/unit/test_config.py  backend/tests/integration/test_health.py
frontend/Dockerfile  frontend/package.json  frontend/tsconfig.json  frontend/vite.config.ts  frontend/eslint config
frontend/src/main.tsx  frontend/src/app.tsx  frontend/src/screens/home.tsx
frontend/src/api/client.ts  frontend/src/api/schema.d.ts (generated)
frontend/src/screens/home.test.tsx
e2e/playwright.config.ts  e2e/tests/skeleton.spec.ts
docs/architecture/21-safety-base/5-results/slice-1.md
```

Added on 2026-12-14, because the tools need them: empty `__init__.py` files, `backend/alembic/env.py` and `script.py.mako`, `frontend/index.html`, `frontend/package-lock.json`, `e2e/Dockerfile`, `e2e/package.json` and `e2e/package-lock.json`.

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | An unknown `LLM_PROVIDER` or `PRODUCT_SOURCE` value stops startup | unit |
| 2 | `/api/health` returns 503 when the database is unreachable, and the body shows no connection string | integration |
| 3 | An error returned by the API has the shape `code`, `message`, `next_action` | integration |
| 4 | `/api/health` returns 200 with the schema version when the database is up | integration |
| 5 | The home page shows an error message when `/api/health` fails | component |
| 6 | The home page shows "ok" when it succeeds | component |
| 7 | `make test` fails when the generated TypeScript types are older than the API | contract |
| 8 | In the e2e project the providers are fake even if `.env` says `claude` | e2e |
| 9 | Browser journey: open the page, see "ok" | e2e |

## Done checklist

Results: [slice-1.md](../5-results/slice-1.md). Reviewed by a separate AI reviewer (9 findings; 1 to 8 fixed, 9 open), not yet by a person.

- [x] Tests 1 to 9 were red first, then green, with the real output pasted in `5-results/slice-1.md`.
- [x] `make up`, `make test`, `make e2e` pass after a rebuild without cache.
- [x] Containers run as a non-root user; web is bound to `127.0.0.1`; the API port is not published (checked with `docker compose config`).
- [x] `.env` is ignored by git; no secret anywhere in the repo or image.
- [x] Ruff, mypy strict, eslint and tsc strict pass in the containers.
- [x] Docs updated and the report of folders touched and not touched written.

## Not in this slice

Accounts, any real screen, the AI adapter, the product source, the other four test containers' real content.
