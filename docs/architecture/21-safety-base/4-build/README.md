# Feature A build plan (Phase 4 draft)

**Status: draft. No code and no tests are written until your "start coding".** The supervisor's written "go" was received (D-30).

Feature A has four slices. Slice 2 from the build order (D-18) was too big for one slice, so it is cut into 2a, 2b and 2c. Slices 3 to 7 keep their numbers.

| Slice | Gives the user | Journeys | Rough size (a guess) |
|---|---|---|---|
| [1 Docker skeleton](01-slice-1-docker-skeleton.md) | Nothing visible yet; proves Docker, tests and the browser test work | none | 1 to 1.5 days |
| [2a Account and age gate](02-slice-2a-account-and-age-gate.md) | Sign up, log in, turned away if under 18 | J4 | 1 day |
| [2b Safety check](03-slice-2b-safety-check.md) | The safety questions, stop screens, the safety gate | J2, J3 | 2 to 3 days |
| [2d Styling](05-slice-2d-styling.md) (draft, built before 2c) | Readable, phone-friendly screens; clear stop screens | none | 0.5 to 1 day |
| [2c Skin profile](04-slice-2c-skin-profile.md) | Skin details, climate, allergies, budget | profile journey | 1 day |

## Order and dependencies

```
1 -> 2a -> 2b -> 2c
```

2b and 2c share no data, so their order can swap. They both change the app's routes and menu, so they are built one after the other, not at the same time. Slice 2b goes first because it is the riskiest.

## Rules for every slice

- Tests first, error cases first (red, then green, then tidy).
- Everything runs in Docker: `make test`, `make e2e`.
- Touch only the files the slice lists. Adding another file means adding a line to the slice doc first.
- No commit and no push by the AI. You review and commit.
- At the end: results in `../5-results/`, docs updated, report of every folder touched and not touched.

## Numbers I chose (please check)

| Choice | Value | Where |
|---|---|---|
| Failed logins before a lock | 5, then 15 minutes | 2a |
| Password minimum | 10 characters (from the design) | 2a |
| Safety result valid for | strictly under 12 hours (from the design) | 2b |
| Avoid list limit | 30 entries, 60 characters each | 2c |
| Weather pre-selected | cool and dry from November to February, hot and humid otherwise | 2c |
| Required profile fields | top goal, weather, budget; the rest may be "not sure" | 2c |

## Waiting on others

- Wording of the stop screens and the signed rules: the medical reviewer (question 1). Until then the wording is a draft and the app is test-data only.
- Decision on 50+ users (question 13): slice 2a stores the age band and does nothing else with it.
