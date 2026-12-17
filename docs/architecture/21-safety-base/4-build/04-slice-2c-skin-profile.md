# Slice 2c: Skin profile

Needs slice 2a (it does not need 2b). The profile screen A1 in [03-inputs.md](../../20-skinwise-mvp/2-design/03-inputs.md).

## Behaviour

1. After registering, and any time later, the user fills in: skin type; acne-prone, dehydrated and sensitive (yes, no, not sure); top goal and up to two other concerns; weather now; mostly in air-conditioning; avoid list; budget in BDT per product.
2. The weather is pre-selected by month: cool and dry from November to February, hot and humid otherwise. The user can change it.
3. Required: top goal, weather and budget. Everything else may be "not sure" or empty.
4. The avoid list is a pick-list of common allergens plus typed entries. A typed entry that is not a known name is kept as exact text and the user is told it was not recognised.
5. Each real change raises the profile **version**; saving the same values again does not. Later, a search records the version it used.
6. A user can read and change only their own profile.

## Files it may touch

```
backend/alembic/versions/ (skin_profiles table)
backend/app/domain/skin_profile.py        enums, validation, default weather by month, avoid-list matching
backend/app/domain/common_allergens.py    the pick-list names
backend/app/services/profile_service.py
backend/app/adapters/db/profile_repository.py
backend/app/api/profile.py
backend/tests/unit/test_skin_profile.py
backend/tests/integration/test_profile_api.py
frontend/src/screens/profile.tsx  frontend/src/components/avoid-list.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/app.tsx
frontend/src/screens/profile.test.tsx
e2e/tests/profile.spec.ts
docs/architecture/21-safety-base/5-results/slice-2c.md
```

"Recognised" in point 4 means: on the pick-list. Feature B widens it to the full ingredient name lists and their synonyms.

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A value outside the allowed set is refused | unit |
| 2 | Budget of zero, negative or absurdly large is refused | unit |
| 3 | A text longer than 500 characters, more than 30 avoid entries, or an entry over 60 characters is refused | unit |
| 4 | `GET /api/profile` before any save returns a clear "no profile yet" answer | integration |
| 5 | Two users each read and change only their own profile | integration |
| 6 | The version rises on a change and stays the same when nothing changed | integration |
| 7 | An unknown typed avoid entry is kept as typed and flagged "not recognised"; the same entry with different capitals or spaces is merged | unit |
| 8 | Default weather is cool and dry in December and hot and humid in July (the clock is an input) | unit |
| 9 | Deleting the account removes the profile | integration |
| 10 | Required fields block saving; a failed save keeps the answers on screen and says so | component |
| 11 | The "not recognised" notice shows for an unknown typed entry | component |
| 12 | Register, fill in the profile, reload: the values are still there | e2e |

## Done checklist

- [x] Tests 1 to 12 red first, then green; output in `5-results/slice-2c.md`.
- [x] `make test` and `make e2e` pass; lint and types clean.
- [x] No profile detail appears in the logs.
- [x] The account-deletion test also covers profiles.
- [x] Feature A as a whole: J2, J3, J4 and the profile journey pass together; summary in `5-results/slice-2c.md`.
- [x] Docs updated; report written.

Built 2026-12-17. Also touched, beyond the list above: `backend/app/main.py`, `backend/app/api/deps.py`, `backend/app/adapters/db/tables.py`, `backend/alembic/versions/0004_skin_profiles.py`, `backend/tests/integration/test_account_deletion.py`, `frontend/src/api/client.ts`, `frontend/src/styles.css` (inputs and select), `frontend/src/app.test.tsx`, `e2e/tests/` (profile spec). Not yet reviewed by anyone.

## Not in this slice

Sending the profile to the AI, "2 quick questions" for skin type (version 1 uses "not sure"), any effect of "sensitive" on exclusions (question 22).
