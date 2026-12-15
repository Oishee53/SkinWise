# Slice 2a: Account and age gate

Needs slice 1. Flow 1 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); rule R-AGE-01.

## Behaviour

1. The first screen asks the age band: under 18, 18 to 49, 50+.
2. **Under 18:** a "turned away" page with the hospital emergency instruction and "ask a parent or see a doctor". Nothing is stored and no request is sent.
3. Otherwise the user registers with email and password (at least 10 characters). The age band is stored; a birth date never is. A session cookie is set (`HttpOnly`, `SameSite=Lax`, 7 days). Only a hash of the token is stored.
4. Log in, log out, and see who is logged in (`GET /api/me`).
5. Five wrong passwords lock that account for 15 minutes.
6. "Delete my account" removes the user and everything that belongs to them.
7. The 50+ band is stored and changes nothing yet (question 13).

## Files it may touch

```
backend/alembic/versions/ (users and sessions tables)
backend/app/domain/age_rule.py            R-AGE-01
backend/app/services/auth_service.py      register, login, logout, delete
backend/app/adapters/db/user_repository.py  backend/app/adapters/db/session_repository.py
backend/app/api/auth.py  backend/app/api/me.py  backend/app/api/deps.py  backend/app/api/security.py
backend/tests/unit/test_age_rule.py  backend/tests/unit/test_auth_service.py
backend/tests/integration/test_auth_api.py  backend/tests/integration/test_account_deletion.py
frontend/src/screens/age-gate.tsx  register.tsx  login.tsx  turned-away.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/app.tsx
frontend/src/screens/*.test.tsx for the screens above
e2e/tests/j4-under-18.spec.ts  e2e/tests/register-login.spec.ts
docs/architecture/21-safety-base/5-results/slice-2a.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | `test_under_18_is_turned_away`: the API refuses an under-18 registration and no user or session row exists | integration |
| 2 | The age gate screen for under 18 shows the hospital emergency instruction and sends no request | component |
| 3 | A password shorter than 10 characters is refused | unit |
| 4 | An email already used is refused with a message on the form | integration |
| 5 | A state-changing request without a JSON content type, or from a wrong origin, is refused | integration |
| 6 | Wrong password and unknown email give the same answer | integration |
| 7 | The sixth attempt within the lock window is refused even with the right password; allowed again after 15 minutes (the clock is an input) | unit |
| 8 | An expired or tampered session cookie gives 401; logout makes the old cookie useless | integration |
| 9 | `GET /api/me` without a cookie gives 401 | integration |
| 10 | The password is stored as an argon2 hash; the database holds no raw session token | integration |
| 11 | The cookie has `HttpOnly` and `SameSite=Lax` | integration |
| 12 | Deleting an account removes the user and sessions and leaves another user untouched | integration |
| 13 | Register and login forms show errors, a loading state and keep the typed email on failure | component |
| 14 | Journey J4 (under 18) and register, log in, log out | e2e |

## Done checklist

- [x] Tests 1 to 14 red first, then green, output pasted in `5-results/slice-2a.md`. (The browser tests were not run red first; the results file says so.)
- [x] `make test` and `make e2e` pass; lint and types clean.
- [x] A forced database error during register leaves no email or password in the log.
- [x] The account-deletion test is written so later slices can add their tables to it.
- [x] Docs updated; report written.

Results: [slice-2a.md](../5-results/slice-2a.md). Reviewed by a separate AI reviewer (12 findings; 10 fixed, 2 left for deployment), not yet by a person.

Also touched, beyond the list above: `backend/app/adapters/db/tables.py`, the `__init__.py` files, `backend/app/main.py`, `backend/pyproject.toml`, `backend/tests/integration/conftest.py`, `frontend/src/api/client.ts`, `frontend/src/screens/account.tsx` (+ test), `frontend/src/app.test.tsx`, `frontend/vite.config.ts`.

## Not in this slice

Password reset, email verification, third-party login, anything about skin or safety.
