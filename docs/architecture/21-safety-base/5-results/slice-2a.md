# Slice 2a results: account and age gate

Date: 2026-12-15. Built and run in Docker inside Ubuntu-22.04. **Reviewed by a separate AI reviewer, not by a person.** Its findings and fixes are in "Review" below. Plan: [02-slice-2a-account-and-age-gate.md](../4-build/02-slice-2a-account-and-age-gate.md).

## What works

- First screen asks the age band. Under 18 shows the turned-away page: "Go to the nearest hospital emergency department now. Do not wait." and "ask a parent or see a doctor". No request is sent, and nothing goes into cookies or browser storage (checked in the browser test).
- Register (email, password of at least 10 characters), log in, log out, "who am I" (`GET /api/me`), and "Delete my account" with a confirm step.
- Passwords are stored as argon2id hashes. The session cookie is `HttpOnly; SameSite=lax; Max-Age=604800; Path=/`. The database holds only the SHA-256 of the cookie token.
- Five wrong passwords lock that account for 15 minutes; the sixth try is refused even with the right password. The clock is an input, so the unit test moves time.
- Every state-changing request must be JSON, and an `Origin` header that does not match `Host` is refused. This is set once on the app, so later routes get it without remembering.
- The database cannot hold an under-18 user: the `age_band` column has a CHECK for `18-49` or `50+`. No birth-date column exists.
- Deleting an account removes the user and sessions. The test finds every table that has a `user_id` column, so later slices that use that column name are checked without editing the test. A table that links to a user another way (through a parent table, or under another column name) must be added to the test by hand.

## Tests failing first (before any code)

| Tests | Output |
|---|---|
| Unit, backend | `2 errors during collection`: `ModuleNotFoundError: No module named 'app.domain'` |
| Integration, backend | `1 failed, 6 passed, 24 errors in 1.02s` (no `users` table; the 6 passing are the slice 1 health tests) |
| Screens | `Test Files 5 failed \| 1 passed (6)`, `Tests 5 failed \| 3 passed (8)` (the four new screen files could not load) |
| Browser | **Not run red before the code.** The first browser run was with the code and failed for a real reason, see "Bug the browser test found". |

## Passing now (after the review fixes)

```
make test   All checks passed! / 30 files already formatted / mypy: no issues in 30 source files
            85 passed in 14.01s
            prettier ok, tsc ok, Test Files 6 passed (6), Tests 31 passed (31)
            generated-types check ok                                              exit 0
make e2e    5 passed (4.6s)                                                       exit 0
```

Counts: backend 11 to 85, screens 3 to 31, browser 2 to 5. Before the review fixes the numbers were 62, 29 and 5.

The checklist item "a forced database error during register leaves no email or password in the log" is a test (`test_a_database_error_during_register_leaves_no_email_or_password_in_the_log`): the response is 500, and neither the email, the password nor the database password appears in the response or the log, and no log record carries a stack trace.

## Do the tests catch breakage?

Each change below was made in a throwaway copy (the repo was not touched) and the whole backend suite run:

| Break | Result |
|---|---|
| Wrong-password count not saved | `1 failed`: the sixth-attempt test |
| Origin and JSON check removed | `2 failed`: form-post and other-origin tests |
| Raw session token stored instead of its hash | `9 failed` |
| Under-18 allowed | `3 failed` (rule, service, API) |

## Review (separate AI reviewer, 12 findings)

The reviewer changed nothing in the repo. I reproduced findings 1 and 4 on the running app myself; the rest I checked in the code or took from the reviewer's reproduction.

| # | Severity | Finding | Result |
|---|---|---|---|
| 1 | High | The lock-out could be bypassed with parallel requests (lost update on the failed-login count). Reproduced: 40 wrong passwords, 20 at a time, gave `40 x 401`, database `failed_login_count=3`, no lock, and the right password then logged in | **Fixed.** Login reads the user row with `SELECT ... FOR UPDATE` and keeps it locked until the route commits. Same attack after the fix: `5 x 401, 35 x 429`, `failed_login_count=5`, lock set, right password refused with 429. New test `test_parallel_wrong_passwords_cannot_get_past_the_lock` |
| 2 | Medium | No test protected the database CHECK against under-18 users | **Fixed.** New test inserts `under-18` directly; with the CHECK removed (fresh database) it fails with `DID NOT RAISE IntegrityError` |
| 3 | Medium | Email normalisation at login was untested | **Fixed.** New tests (case, spaces, wrong-case guesses count towards the lock). With normalisation removed from login, 3 tests fail |
| 4 | Low-medium | An email with a NUL character gave a 500 on register and login | **Fixed.** Now 422 `invalid_email` on register and a normal 401 on login. Same request on the running app: `500` before, `422` after |
| 5 | Low | Zero-width and look-alike characters allowed in emails | **Fixed.** Control and format characters are refused; emails are NFKC-normalised, so a fullwidth "a" is the same email as "a" (409) |
| 6 | Low | Passwords over 200 characters got a generic error | **Fixed.** Message and form hint now say "10 to 200 characters"; the same for emails over 254 |
| 7 | Low | Expired session plus "Delete my account" left the logged-in screen with an error | **Fixed.** A 401 from logout or delete returns to the start screen (screen test) |
| 8 | Low | The age gate and the under-18 hospital text waited for `/api/me` | **Fixed.** If `/api/me` fails, the age question is shown with the "not available" notice; under 18 still gets the hospital instruction (screen test). While the call is pending (up to 10 seconds) the page says "Loading…" |
| 9 | Low | No request body size limit | **Not fixed.** Belongs at the proxy; note for deployment |
| 10 | Low | Four behaviours removable with tests green (logout cookie clearing, delete cookie clearing, the password check for an unknown email, the email length check) | **Fixed.** Tests added; each break now fails 1 to 2 tests |
| 11 | Low | Three overstated claims in this file | **Fixed.** The browser test now also checks `sessionStorage`; the deletion-test sentence is reworded above; the lock-out trade-off is written below |
| 12 | Low | The origin check compares the host only, not `http` against `https` | **Not fixed.** Browsers cannot forge it; compare the scheme when HTTPS is used |

Fixes were tests first. Before the fixes: backend `14 failed, 71 passed`; screens `4 failed, 27 passed`. Findings 2, 3 and 10 were gaps in tests of code that already worked, so they could not fail first; each was shown by breaking the code in a throwaway copy (table above and the fix-by-fix results in this section).

Trade-off worth knowing: because lock-out is per account, anyone who knows an email can lock that account for 15 minutes with 5 wrong tries, repeatedly. Accepted for a prototype (the design only asks for per-account limits).

Note: my first mutation run for finding 2 passed 85 tests only because the test database still held the constraint from an earlier run; I repeated it on a fresh database before counting it.

## Bug the browser test found

The first `make e2e` run: `2 failed, 3 passed`. After "Create account" the email never appeared. Cause: Vite's proxy shorthand (`"/api": "http://api:8000"`) replaces the `Host` header with `api:8000`, so the API saw `Origin: http://127.0.0.1:5173` against `Host: api:8000` and refused every browser request with 403 `wrong_origin`. The Python tests could not see this (their client always sends a matching host). Fix: `frontend/vite.config.ts` now uses `{ target, changeOrigin: false }`, so the browser's Host is kept. After the fix a call through the proxy returned `201 Created` with the cookie, and `make e2e` gave `5 passed`. Lesson for deployment: whatever proxy sits in front of the API must keep the browser's `Host`.

## Differences from the plan

Files added or changed that the slice doc did not list:

- `backend/app/adapters/db/tables.py` (table definitions), `__init__.py` in `domain`, `services`, `adapters`, `adapters/db`.
- `backend/app/main.py` (router registration and the app-wide request check), `backend/pyproject.toml` (`argon2-cffi==25.1.0`).
- `backend/tests/integration/conftest.py` (app and client fixtures; empties `users` before each test).
- `frontend/src/api/client.ts`, `frontend/src/screens/account.tsx` and its test, `frontend/src/app.test.tsx`.
- `frontend/vite.config.ts` (the Host fix above).

Choices made:

- A locked account gets its own answer (429 `too_many_attempts`), not the generic wrong-password answer. A person who tries five times on a real email learns that the email has an account. Accepted for a prototype because it tells a real user what to do. Wrong password and unknown email are identical, and the unknown-email path also runs a password check so timing is similar.
- Registering with an email already used says so (test 4 asks for it). That also tells anyone that the email has an account.
- A request with no `Origin` header is allowed (curl, the tests). The JSON-only rule still blocks forms from other sites.
- The cookie has no `Secure` flag, because the prototype runs on plain `http://127.0.0.1`. Deployment is out of scope; when it happens the cookie must get `Secure`.
- The "Status: ok / schema version" health line from slice 1 is still shown at the bottom of every screen so the slice 1 browser test keeps passing. It should go when a later slice adds a real home screen.
- The 50+ band is stored and changes nothing (question 13).

## Not done

- No review by a person. The AI review fixes above have not been re-reviewed.
- Request body size limit and the `http`/`https` origin check (review findings 9 and 12): deployment topics.
- Expired session rows stay in the table until the user logs out or deletes the account. Fine for a prototype; needs a cleanup job later.
- Lock-out is per account only. There is no limit per address (the design only asks for per account).
- `e2e/` still has no lint or type check (slice 1 finding 9, still open).
- Not run: anything outside Docker; `make seed` (does not exist yet).

## State left behind

The dev stack from `make up` is running (api, db, web) at http://127.0.0.1:5173 on the new code. I created one probe user in its database while debugging and deleted it again. Stop it with `make down` (or `make reset` to also delete its data).
