# Slice 1 results: Docker walking skeleton

Date: 2026-12-15. Built and run in Docker inside Ubuntu-22.04 (Docker 28.5.1, Compose 2.40.3). **Reviewed by a separate AI reviewer, not by a person.** Its findings and fixes are below.

## What works

- `make up` starts `web`, `api` and `db`; all three report healthy.
- `http://127.0.0.1:5173` shows "Status: ok" and the schema version 0001.
- With the database stopped, `/api/health` returns 503 and the page shows a plain error. With the API stopped, the proxy returns 502.
- The API stops at start on an unknown `LLM_PROVIDER` or `PRODUCT_SOURCE`.
- A bad request body gets the same `code`, `message`, `next_action` error and never repeats what was sent.
- An unexpected error becomes a 500 and the log holds the error type only.

## Tests failing first (placeholder code)

| Tests | Output |
|---|---|
| 1 to 4, backend | `10 failed, 1 warning in 0.46s` |
| 5, 6, screen | `Tests 3 failed (3)` |
| 8, browser | `Expected llm_provider "fake", received "claude"` (run without the e2e override) |
| 9, browser | `getByText('Status: ok') ... element(s) not found` |

Test 7 is a check in `make test`, not a test file. It was shown to fail by editing the generated types: `make test` exit 2, with `- schema_version: number; + schema_version: string;`.

## Passing after a rebuild without cache (after the review fixes)

```
make test   All checks passed! / 11 files already formatted / mypy: no issues in 11 source files
            11 passed in 1.03s
            prettier ok, tsc ok, Tests 3 passed (3)          exit 0
make e2e    2 passed (1.5s), with .env set to LLM_PROVIDER=claude   exit 0
make up     api, db, web healthy                              exit 0
```

## Done checklist

| Item | Result |
|---|---|
| Tests 1 to 9 red, then green | Yes (7 as described above) |
| `make up`, `make test`, `make e2e` after no-cache build | Pass |
| Non-root; web on `127.0.0.1` only; API port not published | `api` and `web` run as user 1000; the only published port is `127.0.0.1:5173`. The `db` container uses the official image's own user handling |
| `.env` ignored; no secret in repo or image | `.env` is ignored; `.env` files at any depth stay out of the images (after fix 4); the password does not appear in the API log. `.env.example` holds the placeholder `change-me` |
| Ruff, mypy strict, eslint, tsc strict | Pass for `backend` and `frontend/src`. The browser-test code in `e2e/` has no lint or type step yet |

## Independent review (2026-12-15)

A separate AI reviewer read every file and ran code in Docker. Findings 1, 2 and 4 I reproduced myself before fixing; the rest I confirmed from the code.

| # | Finding | Fix | Shown failing first |
|---|---|---|---|
| 1 | Bad request bodies got FastAPI's default 422, which repeats the input (a password in slice 2a) | Handler returns the standard error without input or field names | Yes: test failed with `"input":"hunter2-secret"` in the body |
| 2 | An unexpected error was logged in full by the server (Starlette re-raises after its 500 handler); my test missed it | A middleware catches the error, logs its type, returns the 500 | Yes: test failed, the error escaped to the server |
| 3 | The "fake providers whatever `.env` says" test passed even without the override | `make e2e` now sets `LLM_PROVIDER=claude`, `PRODUCT_SOURCE=skinnora` and a dummy key itself | Yes: with the override removed `make e2e` exit 2, `"llm_provider": "claude"` |
| 4 | `.dockerignore` skipped only a top-level `.env`; `backend/.env` or `frontend/.env.local` went into images | Patterns changed to `**/.env` and `**/.env.*` | Yes: a test build with the old patterns listed `sub/.env.local`; with the new ones nothing |
| 5 | Most `.env` settings never reached the API container | All of them are passed on, with defaults; `api-test` forces the key empty and test tools on | Yes: `docker compose config` before and after |
| 6 | `alembic revision` failed in the container (read-only folder); the template lacked imports | Folder writable; template fixed; lint knows `alembic` is a library | Yes: `Read-only file system` before; a generated file now passes ruff, format and mypy |
| 7 | The password was stored twice, and an `@` in it broke the database address | The address is built from `POSTGRES_PASSWORD`; `.env.example` says letters and digits only | Yes: `DATABASE_URL` stayed `change-me` when the password changed |
| 8 | Test 4 hard-coded schema version `0001` | Compares with the newest migration file | Not run separately: shown only to work with a temporary second migration |
| 9 | A failed run deletes its logs and screenshots; `e2e/` is not linted | Not fixed | |

## Differences from the plan

- `/api/health` also returns `llm_provider` and `product_source`, so the browser test can check them.
- The web service has a second name, `skinwise-web`: the test browser forced HTTPS for the name `web`.
- Only `frontend/src` and `index.html` are mounted, so there is no `node_modules` volume.
- The browser-test image is built from `e2e/Dockerfile`.
- `httpx2` instead of `httpx`: the test client says `httpx` is deprecated.
- TypeScript 5.9.3, not 7: the lint and type-generation tools do not support 7 yet.
- `DATABASE_URL` is no longer in `.env`; compose builds it from `POSTGRES_PASSWORD`.
- Extra files are listed in the slice doc.

## Not done

- Review by a person.
- Finding 9: failed browser runs delete their traces; `e2e/` has no lint or type check.
- One log line per request with a request id ([06](../../06-reliability-and-scalability.md)); not in this slice's list. It needs a slice.
- Python packages: only direct ones are pinned. Base images are pinned by tag, not digest.
- The screen tests print the expected errors to the console.
