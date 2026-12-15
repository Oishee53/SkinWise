# Slice 2b: Safety check

Needs slice 2a. The riskiest slice: it holds the rules that decide "stop". Flow 2 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); questions in [03-inputs.md](../../20-skinwise-mvp/2-design/03-inputs.md); rules and gate in [05-guardrails-and-security.md](../../05-guardrails-and-security.md).

## Behaviour

1. After login the user sees the safety form: twelve warning-sign questions (yes or no, never pre-filled, cannot be skipped) and the health questions (pre-filled from last time, with "skip" where the table allows it).
2. Submitting runs the rules on the server and returns the strongest outcome: EMERGENCY ("Go to the nearest hospital emergency department now. Do not wait."), SEE_DERMATOLOGIST (reason and what to bring), PROCEED_WITH_CAUTION (what is excluded and why) or PROCEED.
3. A stop ends the journey. Re-answering the questions is the only way back. Choosing "perioral dermatitis" as the skin condition is a stop (R-DERM-08): "see a doctor or pharmacist", no products.
4. PROCEED and PROCEED_WITH_CAUTION show the two buttons ("I have a routine", "Start from scratch"). They lead to a "coming soon" page until features B and C exist.
5. After 30 days, or when the user presses "Is there anything new?", every question is shown again with answers pre-filled, except the warning signs.
6. **The safety gate** (a function other features will call): a search, choice or start is allowed only if the newest assessment, across all sessions, is PROCEED or PROCEED_WITH_CAUTION, was made in this login session, is under 12 hours old and uses the current rules version.
7. A stop is saved, and then overrides any earlier "proceed". If saving a stop fails, the stop screen still shows. If saving a proceed fails, the user sees "we cannot check safety right now" with the hospital emergency instruction, built into the frontend.
8. R-DERM-07 (reaction to a product) is not in this slice; feature D adds it to the same rule file.

## Files it may touch

```
backend/alembic/versions/ (safety_assessments table)
backend/app/domain/safety_rules.py     every rule: id, source, sign-off date; RULES_VERSION
backend/app/domain/safety_outcome.py   outcomes, strongest wins, the exclusions structure
backend/app/domain/safety_gate.py      the gate, with the clock as an input
backend/app/services/assessment_service.py
backend/app/adapters/db/assessment_repository.py
backend/app/api/safety.py  backend/app/api/deps.py (gate dependency)
backend/tests/unit/test_safety_rules.py  test_safety_outcome.py  test_safety_gate.py
backend/tests/integration/test_safety_api.py  test_gate_dependency.py
frontend/src/screens/safety-check.tsx  emergency.tsx  see-dermatologist.tsx  caution.tsx  home.tsx  coming-soon.tsx
frontend/src/components/yes-no-question.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/app.tsx
frontend/src/screens/*.test.tsx for the screens above
e2e/tests/j2-swelling.spec.ts  e2e/tests/j3-mole.spec.ts  e2e/tests/safety-30-days.spec.ts
docs/architecture/21-safety-base/5-results/slice-2b.md
```

The gate test uses a small guarded route that exists only in the test code.

The exclusions structure uses the tag names from the domain model (`RETINOID`, `HYDROQUINONE`, and so on). The ingredient name lists come in feature B. Where a rule says "acids" it means both `EXFOLIATING_ACID` and `SALICYLIC_ACID` (the reviewer confirms). Feature B also reads this structure to warn about products the user already uses (R-CUR-01, D-24), so keep it readable on its own.

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A missing warning-sign answer is an error, never "no" | unit |
| 2 | A partial submission with a "yes" gives a stop and is saved; without a "yes" it is refused | integration |
| 3 | Skipping a warning sign, or "taking isotretinoin now", is refused | unit |
| 4 | Each skip counts as "yes": pregnancy, prescription, finished isotretinoin, procedure; a skipped condition applies both condition rules and never R-DERM-08 | unit |
| 5 | Each of R-EMG-01 to 07 alone gives EMERGENCY, and passes when "no" | unit |
| 6 | Each of R-DERM-01 to 06, and R-DERM-08 (perioral dermatitis), alone gives SEE_DERMATOLOGIST, and passes when "no"; the condition question takes several answers, and eczema with perioral dermatitis is still a stop | unit |
| 7 | Emergency and dermatologist together give EMERGENCY (strongest wins) | unit |
| 8 | Each caution rule gives the right exclusions, and combined rules add up (R-PREG-01 to 03, R-ISO-01, R-RX-01, R-PROC-01, R-COND-01, R-COND-02); R-PREG-04 sets a preference and excludes nothing | unit |
| 9 | Every rule has a unique id and a source text | unit |
| 10 | Gate: no assessment; a stop after a proceed; a proceed from another session; 11 h 59 min allowed and 12 h 00 min refused; an old rules version refused | unit |
| 11 | A guarded route refuses after a stop and allows after a fresh proceed | integration |
| 12 | A database error while saving a stop still returns the stop; while saving a proceed it returns an error and no proceed | integration |
| 13 | A forced database error leaves no answers in the log | integration |
| 14 | `GET /api/safety/answers/latest`: no warning-sign answers returned; says when the answers are older than 30 days; one user never sees another's | integration |
| 15 | Warning-sign inputs are empty on load; the form cannot be submitted until each is answered | component |
| 16 | The emergency and dermatologist screens show; an API failure shows the fail-closed text with the hospital instruction; no phone number is shown | component |
| 17 | After 30 days, or "anything new", every section is expanded and pre-filled except warning signs | component |
| 18 | Journeys J2 (lips swelling), J3 (mole changed), and the 30-day form | e2e |

## Done checklist

- [x] Tests 1 to 18 red first, then green; output in `5-results/slice-2b.md`. (Browser tests were not run red first; said there.)
- [x] Every rule branch has a test (blocking and passing).
- [x] Rules without a medical sign-off are listed in the result file; the stop-screen wording is marked draft.
- [x] `make test` and `make e2e` pass; lint and types clean.
- [x] The account-deletion test now also covers assessments.
- [x] Docs updated; report written.

Built 2026-12-15. Also touched, beyond the list above: `backend/app/config.py` (`enable_test_tools`), `backend/app/main.py`, `backend/app/api/test_tools.py`, `backend/app/adapters/db/tables.py`, `backend/tests/integration/test_account_deletion.py`, `frontend/src/api/client.ts`, `frontend/src/screens/routine-choice.tsx`, `safety-flow.tsx` and their tests, `e2e/tests/helpers.ts`. `home.tsx` was not touched. Not yet reviewed by anyone.

## Not in this slice

Reaction rules (feature D), routine rules (feature B), the ingredient name lists, any search.
