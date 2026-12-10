# Slice 4c: Choose and exclude

Needs slice 4b. Flow 5 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); routine item changes in [03-domain-model.md](../../03-domain-model.md).

## Behaviour

1. **Choose** a result: `POST /api/routine-items` with a recommendation id. Before anything is saved the server checks again: the safety gate, that the recommendation belongs to the user and its search is not expired, that the product **still** passes the hard filters (stock, budget, avoid list, exclusions, safety answers, list age), and that the routine check does not break a block rule with the kept products.
2. If every check passes, the product becomes a routine item from the app, status `PATCH_TESTING`, with the item it replaces recorded (that item is **not** stopped yet).
3. If any check fails, nothing is saved and the screen says why and what to do (check safety, or search again).
4. Only one item can be `PATCH_TESTING` per user (database-enforced). Another one gives "finish that test first". Two clicks create one item.
5. **Exclude:** `POST /api/exclusions` stores "never show this product to this user again" (reason: user chose). It never appears in a later search. A result that has just been excluded disappears and the user can search again.
6. Counting days, "start using", stopping, and check-ins are feature D.

## Files it may touch

```
backend/alembic/versions/ (routine_items fields: replaces; product_exclusions table with product or normalised name; one-patch-test index)
backend/app/domain/choose_rules.py        the re-check, pure
backend/app/services/choose_service.py  exclusion_service.py
backend/app/adapters/db/routine_repository.py  exclusion_repository.py
backend/app/api/routine_items.py  backend/app/api/exclusions.py
backend/tests/unit/test_choose_rules.py
backend/tests/integration/test_choose_api.py  test_exclusions_api.py
frontend/src/components/product-card.tsx  frontend/src/screens/results.tsx  frontend/src/screens/routine.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/screens/results.test.tsx
e2e/tests/j1-replace-cleanser.spec.ts (extended)
docs/architecture/23-find-products/5-results/slice-4c.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | No gate, a stop after the search, or an expired search: refused, nothing saved | integration |
| 2 | Another user's recommendation: 404 | integration |
| 3 | Refused when, since the search: the product went out of stock, the profile added an allergen, an exclusion was added, the list became stale, a new safety answer excludes it | unit |
| 4 | Refused when the choice would add a routine rule break, or add a strong active while a kept product is unknown | unit |
| 5 | A second `PATCH_TESTING` item is refused with "finish that test first"; the database index holds even under two parallel requests | integration |
| 6 | Two quick clicks create exactly one item | integration |
| 7 | A refusal leaves no half-saved item or exclusion | integration |
| 8 | A successful choice creates one `PATCH_TESTING` item with the replaced item recorded, and the replaced item keeps its status | integration |
| 9 | An exclusion is stored once; the product never appears in a later search; another user's search is not affected | integration |
| 10 | Deleting the account removes items and exclusions | integration |
| 11 | The screen shows each refusal reason in plain words; a chosen product appears on the routine screen as "patch testing"; an excluded one disappears | component |
| 12 | Journey J1 in full up to choosing | e2e |

## Done checklist

- [ ] Tests 1 to 12 red first, then green; output pasted in `5-results/slice-4c.md`.
- [ ] The re-check uses the same filter functions as the search (no second copy of the rules).
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Patch test progress, start using, stop, reaction, check-in (feature D); several products at once (slice 5b).
