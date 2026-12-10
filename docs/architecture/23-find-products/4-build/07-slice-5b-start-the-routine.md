# Slice 5b: Start the routine

Needs slices 4c and 5a, and feature D's 6a, 7a and 7b (all built earlier by D-25). Flow 5 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); routine item changes in [03-domain-model.md](../../03-domain-model.md); rule R-ONE-01 (one new product at a time).

## Behaviour

1. On a from-scratch result the user presses "Start this routine". The server runs the same re-check as slice 4c on **every** product and on the whole routine: the safety gate, an unexpired search, the hard filters, the routine rules.
2. If all pass, the routine items are created together: the first product is `PATCH_TESTING` and the rest are `PLANNED`, in a fixed order: cleanser, moisturiser, sunscreen, targeted product (so the sunscreen starts before the active).
3. If any product fails, **nothing** is created and the screen says which product failed and why.
4. Only the first product can be patch tested. The next step unlocks when every earlier step has had its first check-in answered "working well" or "no change yet", **or is stopped** (however it was stopped). "Start next product" needs that product's stored data to be within the age limits (otherwise it says the product information is out of date and creates nothing), re-checks the gate, the filters and the routine rules, and needs no other test running.
5. A user can have one unfinished from-scratch plan at a time. A second "Start" is refused with a plain message until the planned items are finished or stopped (stopping is feature D).
6. The user's own current products are not changed. When a step reaches "start using", it is checked against everything still in use (slice 6a); a clash names the product to stop first. The screen says, in fixed text, "stop your current products as you start the new ones; if one was prescribed, ask your doctor first".
7. Two clicks create one plan.
8. A stopped step offers "find another" (the new item takes its place in the plan order) or "skip" (the next step unlocks).
9. While a plan is unfinished, no other new product can be chosen, except to replace a stopped step.

## Files it may touch

```
backend/alembic/versions/ (routine_items: order in plan)
backend/app/domain/choose_rules.py        reused; add the whole-plan version
backend/app/domain/plan_rules.py          unlock and order (pure)
backend/app/services/routine_item_service.py   start next product
backend/tests/unit/test_plan_rules.py
backend/app/services/choose_service.py    start_plan
backend/app/api/routine_items.py          POST /api/routine-items accepts a plan
backend/tests/unit/test_choose_rules.py
backend/tests/integration/test_start_plan_api.py
frontend/src/screens/routine-result.tsx  frontend/src/screens/routine.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/screens/routine-result.test.tsx
e2e/tests/j13-scratch-plan.spec.ts (extended)
docs/architecture/23-find-products/5-results/slice-5b.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | No gate, a stop after the search, or an expired search: refused, nothing saved | integration |
| 2 | One product no longer passes (stock, avoid list, exclusion, list age): the whole start is refused and the reason names that product | unit |
| 3 | The routine now breaks a rule: refused with the rule | unit |
| 4 | Another `PATCH_TESTING` item exists: refused | integration |
| 5 | An unfinished plan exists: a second start is refused | integration |
| 6 | A failure part-way leaves no items (all or nothing) | integration |
| 7 | A success creates exactly one `PATCH_TESTING` item and the rest `PLANNED`, in the fixed order, with the right times of day | integration |
| 8 | Two quick clicks create one plan; another user's search gives 404 | integration |
| 9 | Deleting the account removes the plan | integration |
| 10 | The screen shows the plan with only the first product testable, the "stop your current products" text, and each refusal in plain words | component |
| 11 | Journey J13: start from scratch, see a compatible routine, start it; only the first product can be patch tested | e2e |
| 12 | The next step unlocks after a positive first check-in or after the earlier step is stopped; not before. A stopped step never locks the plan | unit |
| 13 | "Start next product" is refused without a passing gate, with another test running, when the product no longer passes the filters or rules, or when its stored data is too old | integration |
| 14 | A replacement for a stopped step takes its place in the order; "skip" unlocks the next one | integration |
| 15 | While a plan is unfinished another new choice is refused | integration |

## Done checklist

- [ ] Tests 1 to 15 red first, then green; output pasted in `5-results/slice-5b.md`.
- [ ] Feature C as a whole: J1, J5, J6, J7, J8 and J13 pass together; summary in `5-results/`.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Stopping an item, patch test days, start using, answering check-ins (feature D).
