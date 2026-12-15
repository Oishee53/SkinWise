# Slice 2b results: safety check

Date: 2026-12-15. Built and run in Docker inside Ubuntu-22.04. **Not reviewed by anyone yet** (no person, no separate AI). **No rule has a medical sign-off and all wording on the result screens is draft.** Plan: [03-slice-2b-safety-check.md](../4-build/03-slice-2b-safety-check.md).

## What works

- After login the user sees the safety form: 12 warning-sign questions (Yes or No, empty on load, no Skip) and the health questions (Yes, No, Skip; "Taking isotretinoin now?" has no Skip; the skin-condition question takes none, several, or Skip).
- The form cannot be sent until every question is answered. All warning signs and all health answers are required; a health question may be answered "Skip".
- `POST /api/safety/assessments` runs the rules on the server and returns `outcome`, `findings` (rule id and draft message), `what_to_bring`, `exclusions`, `rules_version` and `saved`. The strongest outcome wins and a stop ends the check: a stop returns only the stop rules and no exclusions.
- **EMERGENCY** shows "Go to the nearest hospital emergency department now. Do not wait." and no phone number. **SEE_DERMATOLOGIST** shows "Please see a doctor", "This is not a diagnosis", the reason and what to bring. Both have one button, "Answer the questions again", which empties the warning signs. There is no routine button on a stop screen.
- **PROCEED_WITH_CAUTION** lists what is left out and why, then "Continue". **PROCEED** goes straight on. Both reach "I have a routine" / "Start from scratch", which lead to "Coming soon".
- A partial submission (only some warning signs) with a "yes" is a saved stop. Without a "yes" it is refused (422 `answers_missing`). A missing warning sign is never read as "no".
- Skipping a warning sign or "taking isotretinoin now" is refused (422 `skip_not_allowed`), also on the API. Skipping pregnancy, prescription, finished isotretinoin or procedure counts as "yes". Skipping the condition question applies R-COND-01 and R-COND-02 and never R-DERM-08.
- `GET /api/safety/answers/latest` returns the health answers of the newest check that has them, when they were given, and whether they are more than 30 days old. It never returns warning-sign answers and only the logged-in user's own.
- Health answers are pre-filled and folded away when fresh; "Is there anything new?" opens them. When older than 30 days (or never given) every health question is open, and the form says so. The warning signs are always empty.
- **The gate** (`gate_allows`, and `require_safety_gate` as a route dependency): allowed only if the user's newest assessment across all login sessions is PROCEED or PROCEED_WITH_CAUTION, was made in this login session, is under 12 hours old and has the current `RULES_VERSION`. No real route uses it yet; the test uses a guarded route that exists only in the test.
- Saving: a stop that cannot be saved is still returned, with `saved: false` and a line on the screen. A proceed that cannot be saved is a 503 `safety_check_unavailable`, and the frontend shows the built-in fail-closed text with the hospital instruction. Any other failure in the form (network, bad answer, proxy page) shows the same text. Nothing shows PROCEED unless the server said so and saved it.
- A database error is logged by type only, never with the answers.
- Account deletion removes the assessments (`ON DELETE CASCADE`; the deletion test now creates one for each user and checks them).

## Tests failing first (before any code)

| Tests | Output |
|---|---|
| Backend, all | `Interrupted: 5 errors during collection`: no `app.domain.safety_outcome`, `safety_gate`, `app.adapters.db.assessment_repository`, `require_safety_gate` |
| Account deletion (the only old file that could load) | `3 failed` (the sign-up helper now posts a safety check) |
| Screens | `Test Files 3 failed \| 5 passed (8)`, `Tests 1 failed \| 30 passed (31)`; the two new screen files could not load |
| Browser | **Not run red before the code.** The first run was with the code (see below). |

## Passing now

```
make test   All checks passed! / 43 files already formatted / mypy: no issues in 43 source files
            223 passed in 22.52s
            prettier ok, tsc ok, Test Files 8 passed (8), Tests 56 passed (56)
            generated-types check ok                                              exit 0
make e2e    9 passed (8.5s)                                                       exit 0
```

Counts: backend 85 to 223, screens 31 to 56, browser 5 to 9.

Things that went wrong on the way:

- First backend run was lint failures (`try/except/pass`, a Yoda comparison) and two mypy errors in a test helper. Fixed, not hidden.
- One screen test failed because it pressed the button again before the first request had finished. The test was wrong, not the code.
- First `make e2e`: `1 failed, 8 passed`. The J2 test searched the whole page for 3 or more digits and found the test email's number and "schema version 0003" in the footer. The test now looks only at the emergency screen.

## Do the tests catch breakage?

Each change was made in a throwaway copy of `backend/` (the repo was not touched), on a fresh database, and the whole backend suite run.

| Break | Result |
|---|---|
| M1 missing warning sign treated as "no" | failed for every sign (my output list was cut at 12 lines, so no total) |
| M2 skip on a warning sign allowed | failed: the API test and one test per sign (list cut at 12 lines, no total) |
| M3 skipped health question counts as "no" | 5 failed |
| M4 perioral dermatitis not a stop | 3 failed |
| M5 gate ignores the login session | 2 failed |
| M6 gate allows exactly 12 hours | 1 failed |
| M7 gate ignores the rules version | 3 failed (see the note below) |
| M8 gate allows a stop | 3 failed |
| M9 a proceed that could not be saved is still returned | 1 failed |
| M10 the pre-fill also reads partial stops | 1 failed |
| M11 the pre-fill is not limited to the user | 2 failed |
| M12 the gate's lookup is not limited to the user | **first 0 failed**, then 1 failed after a new test (below) |
| M13 the database cascade removed | 2 failed |

- **M12 found a gap.** With the lookup not limited to the user, all 222 tests still passed, because the session check hid it. Such a bug would let one user's stop close another user's gate. I added `test_another_users_stop_does_not_close_this_users_gate`; it now fails with the break.
- **M7 note:** in that run one older test, `test_an_expired_session_gives_401` (slice 2a), failed as well. I could not explain it. It passed in 5 runs on its own and in the 3 full `make test` / backend runs that followed. Possibly a timing flake; treat as unproven.
- Two of my first break attempts did nothing (a `sed` that made the file invalid, and an extra response field that Pydantic ignores). I redid them properly (M4, M10) and dropped the useless one.
- The browser tests and the screen tests were not mutation-checked.

## Rules and sign-off

All rules live in `backend/app/domain/safety_rules.py` with an id, a source text and `signed_on` (empty). **None has a medical sign-off.** `RULES_VERSION = "2026-12-15"`; change a rule only together with that value.

| Rule | Where it stops or limits | Source quality (from the file) |
|---|---|---|
| R-EMG-01 to 07 | EMERGENCY | NHS pages |
| R-DERM-01 to 05 | SEE_DERMATOLOGIST | NHS, AAD; 02, 03 and 05 partly; "8 weeks" is a careful default |
| R-DERM-06 | taking isotretinoin now | partly NHS |
| R-DERM-08 | perioral dermatitis chosen | PCDS and BAD leaflets |
| R-PREG-01 | no retinoid, no hydroquinone; mineral sunscreen first | AAD |
| R-PREG-02 | also no salicylic acid, benzoyl peroxide, exfoliating acids | careful default, stricter than NHS |
| R-PREG-03 | also `PREGNANCY_AVOID` | shop and blog articles, not a health body |
| R-PREG-04 | prefers `PREGNANCY_PREFERRED`, excludes nothing, adds "ask your doctor" | mostly shop and blog articles |
| R-ISO-01 | no acids, no retinoids for 12 months | partly JAMA; 12 months is a careful default |
| R-RX-01 | basics only, "ask your prescriber" | careful default |
| R-PROC-01 | no targeted actives for 4 weeks | partly AAD; 4 weeks is a careful default |
| R-COND-01 | eczema or rosacea: no acids, retinoids or fragrance | partly AAD |
| R-COND-02 | other condition: no targeted actives | careful default |

Draft wording (needs the reviewer): every `message` in the rules file, the "What to bring" list, and the texts on the emergency, dermatologist and caution screens and the fail-closed text.

Decision I made that the reviewer should confirm: where a rule says "acids" it means both `EXFOLIATING_ACID` and `SALICYLIC_ACID` (the slice doc already asked for this).

Not in this slice, as planned: R-AGE-01 (slice 2a), R-DERM-07 and R-HIST-01 (feature D), R-HQ-01, R-ALG-01 and R-ING-01 (product filters), the routine rules (feature B), the ingredient name lists, any search.

## Differences from the slice plan

- `home.tsx` was not touched (it is the health line). The two buttons are in the new `routine-choice.tsx`, and `safety-flow.tsx` joins the screens.
- Added `Settings.enable_test_tools` (default off) and `POST /api/test-tools/age-data`, which exists only when that is on. The 30-day browser test needs it; `compose.e2e.yaml` already set the variable. A unit test checks the route is a 404 when it is off. **Before any deployment, check that variable is not set.**
- The condition body has no defaults (`selected` and `skipped` are both required), to keep one schema in the generated types.
- A stop answered again straight away is allowed. Re-answering is the only way back by design, so a user can change a "yes" to a "no" at once; the stop is still saved and the form is shown with empty warning signs.

## Trade-offs and not done

- No limit on how often the check can be submitted.
- The answers (including health answers) are stored as JSON in the database in plain text. Deleting the account removes them. Not encrypted at rest.
- The gate is only tested through a guarded test route. The first real route that uses it is in feature B.
- `older_than_30_days` counts from the newest check that has health answers, not from the last login.
- Closed `<details>` content is found by the screen tests; I did not check how every browser's find-in-page treats it.
- Open from before: review findings 9 and 12 of slice 2a, finding 9 of slice 1.

## Open items

- The medical reviewer: sign-off for all rules above and for the draft wording.
- Review of slices 1, 2a and 2b by a person.
- The supervisor's answers, and the deadline plan (31.5 working days against about 19).
