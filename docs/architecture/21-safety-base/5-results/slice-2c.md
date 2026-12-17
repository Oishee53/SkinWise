# Slice 2c results: skin profile

Date: 2026-12-17. Built and run in Docker from `C:\Users\Masum\Desktop\SkinWise`. **Not reviewed by anyone.** The pick-list names are a draft the medical reviewer has not seen. Plan: [04-slice-2c-skin-profile.md](../4-build/04-slice-2c-skin-profile.md).

## What works

- `GET /api/profile` returns the saved profile, or `profile: null` and `version: null` before the first save. It always also returns `suggested_weather` (cool and dry from November to February, hot and humid otherwise, by Bangladesh time) and the avoid-list pick-list.
- `PUT /api/profile` checks and saves. Required: top goal, weather, budget. Optional: skin type, acne-prone, dehydrated, sensitive (default "not sure"), up to 2 other concerns, air-conditioning (yes, no, empty), avoid list.
- Refused with a fixed message that never repeats what was typed (422 `invalid_profile`): budget below 1 or above 100,000 BDT or not a whole number (true/false and decimals are refused); more than 2 other concerns, a repeated concern, or the top goal chosen again; more than 30 avoid entries; an entry over 60 characters or with a control or hidden character. Blank entries are dropped. Values outside the allowed sets and missing required fields give the general 422 `invalid_request`.
- Avoid list: an entry is "recognised" only if it is on the pick-list. Capitals, extra spaces and look-alike forms are ignored when comparing, so "mystery oil" and "MYSTERY  OIL" merge into the first one typed. The entry is kept as typed, not changed to a known name.
- **Version:** 1 on the first save, then +1 only for a real change. Capitals, spacing and the order of the avoid list do not count as a change. The row is locked while saving, so parallel saves are counted one by one. Two parallel first saves make one row at version 1.
- A user reads and saves only their own profile (one row per user). Deleting the account deletes the profile (`ON DELETE CASCADE`; the deletion test now saves a profile for each user and finds the table by itself).
- Screen "Your skin profile" (under the safety check, after login): all fields, weather pre-selected, at most 2 other concerns with the top goal excluded from them, avoid list with tick boxes and typed entries (add, remove, 60-character check), whole-number budget check. On save it shows "Saved." and "Profile version N", and a "not recognised" line for each unknown typed entry. A failed save says "Your profile was not saved. Your answers are still here." and keeps the form as it was. A failed load shows "We could not load your profile" and "Try again".
- No profile detail in the log: a forced database error gives 500 and neither the avoid entry nor the budget appears in the log or the response (logs hold the error type only).
- No new package. Migration `0004`.

## Tests failing first (before any code)

| Tests | Output |
|---|---|
| Backend | `2 errors during collection`: no `app.adapters.db.profile_repository`, no `app.domain.common_allergens` |
| Account deletion (the only old file that could still load) | `3 failed` (it now saves a profile) |
| Screens | `Test Files 1 failed \| 1 passed (2)`: `profile.test.tsx` could not load |
| Browser | `2 failed, 13 passed`: both new profile tests (30 s timeouts: the form did not exist) |

## Passing now

```
make test   All checks passed! / 51 files already formatted / mypy: no issues in 51 source files
            297 passed in 30.40s
            prettier ok, tsc ok, Test Files 10 passed (10), Tests 76 passed (76)
            generated-types check ok                                              exit 0
make e2e    15 passed (17.0s)                                                     exit 0
```

Counts: backend 223 to 297, screens 59 to 76, browser 13 to 15.

Things that went wrong on the way:

- First backend run: `2 failed, 294 passed`. One was my test using a budget over the limit (424242), so it got 422 instead of reaching the database error. The other was a real design gap: saving "mystery oil" over a saved "Mystery Oil" raised the version, because the profiles were compared as typed. I added `same_profile` (capitals, spacing and order ignored) and a test for the order.
- Ruff import-order error; fixed.
- First `make test`: the generated-types check failed because Prettier had reformatted `schema.d.ts` (known issue from slice 2a). Regenerated with `make types`.
- First `make e2e`: `1 failed, 14 passed`. The "Top goal" label wrapped the whole select, so its name contained all the option names and `getByLabel("Oiliness")` found two elements. I changed the screen to a separate label for the select (better for screen readers too) and made the test exact.

## Do the tests catch breakage?

Each change was made in a throwaway copy of `backend/` on a fresh database; every mutation applied and every one made tests fail.

| Break | Result |
|---|---|
| P1 every save raises the version | 5+ failed |
| P2 the version never rises | 2 failed |
| P3 reading not limited to the user | 1 failed |
| P4 the row is not locked | 1 failed (parallel saves) |
| P5 budget range not checked | 5+ failed (list cut at 5 lines) |
| P6 a true/false budget accepted | 1 failed |
| P7 duplicates not merged | 3 failed |
| P8 February not cool and dry | 1 failed |
| P9 weather by UTC, not Bangladesh time | 2 failed |
| P10 profile survives account deletion | 2 failed |
| P11 avoid-list order counts as a change | 1 failed |

Not mutation-checked: the screens and the browser tests.

## Looked at by eye

On the dev stack at 375 px wide I looked at the top half of the profile form (skin type, three yes/no/not sure groups, top goal, other concerns). It reads cleanly. I did not look at the avoid list, the budget or the saved states, and not at desktop width. The test account was deleted afterwards.

## Decisions and trade-offs

- Where the profile sits: below the safety check on the same page, because there is no menu yet. A stop screen therefore still shows a profile form below it. The profile does not need the gate (the plan says so), but you may prefer it hidden after a stop.
- The "not recognised" line appears only right after a save, not on later page loads.
- Pick-list (draft, 14 names): Fragrance, Essential oils, Alcohol denat., Lanolin, Parabens, Sulfates (SLS), Propylene glycol, Benzyl alcohol, Methylisothiazolinone, Formaldehyde releasers, Cocamidopropyl betaine, Nickel, Nut oils (almond, peanut), Soy. I chose these; the reviewer should confirm.
- Budget limit 100,000 BDT is my number (the plan only said "absurdly large").
- "Sensitive" has no effect on any rule (open question 22), as planned. Nothing is sent to the AI.
- The profile has no history: only the current values and a version number are kept.
- No limit on how often the profile can be saved.
- The profile answers are stored as plain database columns (the domain model marks it "some" sensitive); not encrypted at rest.

## Feature A as a whole

J2 (lips swelling), J3 (changed mole), J4 (under 18), registration and login, the 30-day form, the layout checks and the profile journey all pass together in one `make e2e` run (15 passed). Feature A is complete except for review and sign-off.

## Open items

- A person to review slices 1, 2a, 2b, 2c and 2d (none has had a person's review; 1 and 2a had a separate AI).
- The medical reviewer: sign-off for the safety rules and wording, and a look at the pick-list.
- The supervisor's answers, and the deadline plan (31.5 working days against about 19).
- Slice 1 finding 9; slice 2a findings 9 and 12 (for deployment).
- Later: Skinnora category map and Korean brand list (slice 4a); Claude Console spend limit and API key before 4d.
