# Slice 6a: Patch test and start using

Needs feature C (choosing creates a `PATCH_TESTING` item). Flow 5 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); item changes in [03-domain-model.md](../../03-domain-model.md); rules R-PATCH-01 and R-ONE-01; decision D-13.

## Behaviour

1. The routine screen shows each item's status. A `PATCH_TESTING` item shows a tracker: day N of 10, the fixed steps (coin-sized spot on the inner arm or elbow, twice a day, wash-off products left on as long as normal, about 5 minutes for a cleanser), and a banner at login: "patch test day N".
2. **"No reaction, start using"** is allowed only from day 7 (the test lasts 7 to 10 days), and only if the safety gate **and the safety re-check** pass: the product is not excluded by the newest safety answers, the avoid list, an exclusion or a reaction report (reports arrive in 6b); its ingredient list is within the age limit; and it adds no routine rule break with the products in use (without the one it replaces). Stock and budget are not re-checked. A refusal names the reason; for a clash it names the other product and offers "I have stopped using it" ("if it was prescribed, ask your doctor first"). A patch test that now fails the re-check shows "do not continue" with the reason. It makes the item `IN_USE`, records the date, and creates its check-in dates (see the README for the dates).
3. When a replacement becomes `IN_USE`, the product it replaces becomes `STOPPED`, without an exclusion. Until then, the screen tells the user to stop the old one first if it is causing a problem.
4. **Stop** is always allowed. It asks "did it not suit you?": yes excludes the product (reason: stopped), no does not. `STOPPED` is final.
5. **Test tool** (only when `ENABLE_TEST_TOOLS=true`): `POST /api/test-tools/age-data` with a number of days moves this account's stored dates back by that many days. A visible banner says "test tools on". With the variable off the route does not exist (404).

## Files it may touch

```
backend/alembic/versions/ (checkins table, in_use_since)
backend/app/config.py  .env.example  compose.e2e.yaml     ENABLE_TEST_TOOLS
backend/app/domain/patch_test.py          day count and eligibility, clock as an input
backend/app/domain/checkin_schedule.py    due dates by category and top goal
backend/app/domain/item_transitions.py    allowed status changes
backend/app/domain/choose_rules.py        the safety part of the re-check, shared with choose
backend/app/services/routine_item_service.py  test_tools_service.py
backend/app/adapters/db/checkin_repository.py  routine_repository.py
backend/app/api/routine_items.py  backend/app/api/test_tools.py
backend/tests/unit/test_patch_test.py  test_checkin_schedule.py  test_item_transitions.py
backend/tests/integration/test_start_using_api.py  test_test_tools_api.py
frontend/src/screens/routine.tsx  frontend/src/components/patch-test-tracker.tsx
frontend/src/components/stop-dialog.tsx  frontend/src/components/test-tools-banner.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/components/*.test.tsx for the above
e2e/tests/patch-test-start.spec.ts
docs/architecture/24-after-you-start/5-results/slice-6a.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | Start using on day 6 is refused; allowed on day 7 and on day 10 (the clock is an input) | unit |
| 2 | Start using without a passing safety gate, on another user's item, or on an item that is not `PATCH_TESTING` is refused | integration |
| 3 | `STOPPED` is final: every change from it is refused | unit |
| 4 | Stop is allowed from `PLANNED`, `PATCH_TESTING` and `IN_USE`; "did not suit me" adds an exclusion, "no" does not | integration |
| 5 | A replacement reaching `IN_USE` stops the replaced item without an exclusion; before that it stays as it is | integration |
| 6 | Check-in dates: basic products 10 days after starting; breakouts week 6 and 12; dark marks week 8; any other goal week 6 (table-driven) | unit |
| 7 | The test route returns 404 when `ENABLE_TEST_TOOLS` is off, works only on the logged-in account, and never touches another user's dates | integration |
| 8 | Aging by N days moves patch test start, in-use date, check-in dates and safety answers back by N, so the safety gate then asks for new answers | integration |
| 9 | A negative, zero or absurd number of days is refused | integration |
| 10 | The tracker shows the day and the fixed steps; the start button is disabled before day 7 with the reason; the test banner shows only when the tool is on | component |
| 11 | Journey: choose a product, age 7 days, answer the safety questions, start using, see `IN_USE` | e2e |
| 12 | Start using is refused when, since choosing, a safety answer, the avoid list or an exclusion excludes the product (reports are tested in 6b), or it clashes with a product still in use; the replaced item is not counted; out of stock or over budget does **not** refuse | integration |
| 13 | A patch test that now fails the re-check shows "do not continue" and the reason; a clash offers "I have stopped using it", and starting then works | component |

## Done checklist

- [ ] Tests 1 to 13 red first, then green; output pasted in `5-results/slice-6a.md`.
- [ ] `ENABLE_TEST_TOOLS` is `false` in `.env.example` and `true` only in the e2e override.
- [ ] The account-deletion test also covers check-ins.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Reports, check-in answers, unlocking the next product (7a), alternatives (7b).
