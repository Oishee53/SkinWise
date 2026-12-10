# Slice 7a: Check-in

Needs slice 6b (6c is not needed). Flow 7 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); rules R-D1-01, R-DERM-05, R-ONE-01; decisions D-14, D-26, D-27; question 11 for the timings.

## Behaviour

1. At login the app asks `GET /api/checkins/due`. A due check-in shows a banner and opens the check-in screen. Due dates come from slice 6a. Only check-ins of items that are `IN_USE` are due, so a stopped item never asks.
2. The check-in starts with the fixed warning-sign question (same rule file as the safety check). A yes records a stop and shows the emergency or doctor screen.
3. Then: "You started <product> N weeks ago. How is it going?" with four answers: working well, no change yet, irritation or reaction, I stopped or it is not suitable. Optional details: what happened (dryness, stinging, redness, breakouts, itching, other), after how many days, times used per week. The screen says before sending that this is saved and can be deleted.
4. What each answer does:
   - **Working well:** nothing more to do; the user may now choose another product.
   - **No change yet, acne under 8 weeks:** keep going; the second date is set.
   - **No change, acne 8 weeks or more** (a `TARGETED` product and top goal breakouts): R-DERM-05, see a dermatologist; a stop is recorded.
   - **No change yet, any other goal or a basic product:** never a stop. Keep going; the next date is 8 weeks later. For dark marks the screen says they usually take months to fade.
   - **Irritation or reaction:** opens the reaction screen (slice 6b or 6c).
   - **Stopped or not suitable:** the item becomes `STOPPED`, the product is excluded, and "find another" is offered (slice 7b).
5. **One new product at a time (R-ONE-01):** choosing is refused while a product chosen in the app is in use and has no answered first check-in, unless that product is the one being replaced. The message says when the check-in is due.
6. A check-in is answered once. If saving fails the screen says so and keeps the answers.
7. `DELETE /api/checkins/{id}/details` removes the optional details of one check-in.

## Files it may touch

```
backend/app/domain/checkin_rules.py       answer to next step; the 8-week acne rule (pure)
backend/app/domain/choose_rules.py        one new product at a time
backend/app/services/checkin_service.py
backend/app/adapters/db/checkin_repository.py
backend/app/api/checkins.py               GET /api/checkins/due, POST /api/checkins, DELETE details
backend/tests/unit/test_checkin_rules.py
backend/tests/integration/test_checkins_api.py
frontend/src/screens/checkin.tsx  frontend/src/components/checkin-banner.tsx
frontend/src/screens/routine.tsx  frontend/src/api/schema.d.ts (regenerated)
frontend/src/screens/checkin.test.tsx
e2e/tests/j11-checkin.spec.ts
docs/architecture/24-after-you-start/5-results/slice-7a.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A warning sign at check-in records a stop and shows the right screen; nothing else is saved | integration |
| 2 | A check-in that is not due, belongs to another user, or is answered twice is refused | integration |
| 3 | Acne: "no change" at 7 weeks 6 days keeps going; at 8 weeks gives R-DERM-05 and records a stop. Dark marks or another goal at 8 weeks or later: no stop (the clock is an input) | unit |
| 4 | Each answer leads to the right next step (table-driven) | unit |
| 5 | "Stopped" sets `STOPPED`, excludes the product, and offers "find another" | integration |
| 6 | "Irritation" opens the reaction screen | integration |
| 7 | A new choice is refused while a started product has no first check-in; replacing that product is allowed; after the check-in a new choice works | integration |
| 8 | A stopped item's check-ins are never due; deleting details works for the owner only (404 for another user) | integration |
| 9 | A failed save keeps the answers on screen and says it was not saved; details can be deleted | component |
| 10 | The banner shows only when due; the notice before sending is shown | component |
| 11 | Journey J11: each answer leads to the right next step (with the test tool moving the dates) | e2e |

## Done checklist

- [ ] Tests 1 to 11 red first, then green; output pasted in `5-results/slice-7a.md`.
- [ ] The timings used (question 11) and the 8-week acne rule are listed in the result file for the reviewer.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Finding the alternative product (7b), unlocking a planned product (5b), typed check-in text, push or email reminders (later).
