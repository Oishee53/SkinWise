# Slice 7b: Alternative and the full loop

Needs slices 6b and 7a. Flows 6 and 7 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); feature C's replace search; decision D-13.

## Behaviour

1. After any stop (a reaction, a check-in, or by hand with "did not suit me"), "find another" leads to the safety check (the gate needs fresh answers after any safety stop), then to a **replace** search for the same category, with the stopped item as the item being replaced.
2. The usual filters already apply: the stopped product is excluded, and a product with a reaction report never appears.
3. Choosing the alternative creates a new `PATCH_TESTING` item. Its place in a from-scratch plan is handled by slice 5b.
4. The full loop works on a test account: find, choose, patch test, start, check-in, stop, alternative, using the test tool to move dates (D-13).

## Files it may touch

```
backend/app/services/search_service.py    start a replace search from a stopped item
backend/app/api/searches.py  routine_items.py
backend/tests/integration/test_alternative_api.py
frontend/src/screens/reaction.tsx  checkin.tsx  routine.tsx  frontend/src/components/find-another-button.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/components/find-another-button.test.tsx
e2e/tests/j16-full-loop.spec.ts
docs/architecture/24-after-you-start/5-results/slice-7b.md  full-loop-walkthrough.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | "Find another" without fresh safety answers is refused and leads to the safety questions, then back to the search | integration |
| 2 | The stopped product, an excluded product and a reported product never appear in the alternative search | integration |
| 3 | After a mild report is deleted the product can appear again; after a red-flag report is deleted it cannot | integration |
| 4 | An item that is not stopped, or another user's item, cannot start an alternative search | integration |
| 5 | A stopped item can be replaced even while its own check-in was never answered | integration |
| 6 | Choosing the alternative while another test is running is refused | integration |
| 7 | The button appears after every kind of stop that excludes or reports the product, and nowhere else | component |
| 8 | Journey J16, the full loop on fake data: choose, patch test, age 7 days, start, age to the check-in, report "stopped", find another, choose it | e2e |

## Done checklist

- [ ] Tests 1 to 8 red first, then green; output pasted in `5-results/slice-7b.md`.
- [ ] **You walk the full loop by hand** on a test account with the test tool (D-13: this is the project's own success check) and write what happened in `5-results/full-loop-walkthrough.md`: find, patch test, check-in, reaction, alternative.
- [ ] Feature D as a whole: J9, J10, J11 and J16 pass together; summary in `5-results/`.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Reminders by push or email, an AI guess at the cause, real users.
