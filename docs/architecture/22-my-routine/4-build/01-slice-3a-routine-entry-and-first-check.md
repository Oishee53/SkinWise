# Slice 3a: Routine entry and routine check

Needs feature A. Flow 3 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); fields in [03-inputs.md](../../20-skinwise-mvp/2-design/03-inputs.md); ingredient lists and rules in [05-guardrails-and-security.md](../../05-guardrails-and-security.md).

## Behaviour

1. After the safety check, "I have a routine" opens the routine screen.
2. The user adds products one by one: category (cleanser, moisturiser, sunscreen, targeted, other), when used (morning, evening, both), and **either** a pasted ingredient list **or** the name only (marked unknown).
3. A pasted list is cleaned (case, spacing, percentages, brackets such as "Aqua (Water)"; commas inside a name such as "1,2-Hexanediol" do not split it) and matched against the ingredient safety lists. A list with fewer than 5 names, or with "..." or "etc.", is not readable: the user is told, and the product is saved as unknown. Ingredients recognised in it **still count** in the clash rules.
4. The user can remove a product.
5. The check shows: findings, with the rule id and the reason; and a "could not check" note naming each unknown product (R-UNK-01). With an unknown product, the rules also say that no strong active may be added (used by feature C).
6. All routine rules are built here, because the search and the choose check depend on them:
   - **R-CLASH-01:** a retinoid with an exfoliating or salicylic acid anywhere in the routine, even in one product.
   - **R-CLASH-02:** vitamin C with a retinoid is fine only if vitamin C is used in the morning and the retinoid in the evening. A product used "both" counts in both.
   - **R-CLASH-03:** benzoyl peroxide with a retinoid at the same time of day.
   - **R-LOAD-01:** more than one strong active (retinoid, exfoliating acid, salicylic acid, benzoyl peroxide) at the same time of day, even inside one product.
   - **R-BAL-01:** a drying product (salicylic acid, benzoyl peroxide, drying cleansing agent) and no moisturiser in the routine.
   - **R-SUN-01:** a retinoid or acid and no sunscreen used in the morning (or both).
   Findings are grouped by pair of products; every rule id that fired is shown. They are warnings, and a "Start from scratch" button is offered (it leads to "coming soon" until feature C).
7. An empty routine shows "nothing to check yet", not an error.
8. The rule functions take the list of items to count as input; which items count for each caller is in 05 ("Which items a check counts").

## Files it may touch

```
backend/alembic/versions/ (routine_items table)
backend/app/domain/ingredient_lists.py     constants: the safety lists, each with source and sign-off
backend/app/domain/ingredient_parser.py    clean and split a pasted list; "readable" test
backend/app/domain/ingredient_matcher.py   names to tags
backend/app/domain/routine_rules.py        the check; all routine rules
backend/app/domain/safety_rules.py         add the routine rule entries (id, source, sign-off)
backend/app/services/routine_service.py
backend/app/adapters/db/routine_repository.py
backend/app/api/routine.py                 GET /api/routine, POST and DELETE /api/routine/own-products, GET /api/routine/check
backend/tests/unit/test_ingredient_parser.py  test_ingredient_matcher.py  test_ingredient_lists.py  test_routine_rules.py
backend/tests/integration/test_routine_api.py  test_account_deletion.py (add routine items)
frontend/src/screens/routine.tsx  add-own-product.tsx
frontend/src/components/routine-check.tsx  frontend/src/screens/home.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/app.tsx
frontend/src/screens/routine.test.tsx  frontend/src/components/routine-check.test.tsx
e2e/tests/j12-retinoid-and-acid.spec.ts  j14-no-sunscreen.spec.ts
docs/architecture/22-my-routine/5-results/slice-3a.md
```

Entering a routine does not need the safety gate. Searching, choosing and starting do (feature C and D).

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A pasted list with "..." or "etc.", with fewer than 5 names, or empty is not readable | unit |
| 2 | A list over 3000 characters or 120 names is refused | unit |
| 3 | Every ingredient list constant is non-empty and has a source, so a list cannot be empty or unloaded | unit |
| 4 | A comma inside a name ("1,2-Hexanediol") does not split it | unit |
| 5 | Case, spacing, percentages and bracketed alternatives all match the same name | unit |
| 6 | Every name in the retinoid, exfoliating acid, salicylic acid, hydroquinone, benzoyl peroxide, vitamin C, drying agent and fragrance lists is tagged (table-driven from the constants) | unit |
| 7 | A name on no list gets no tag (the known limit, written down) | unit |
| 8 | R-UNK-01: a name-only product gives "check incomplete" naming it, and no crash | unit |
| 9 | R-CLASH-01 blocking: retinoid with glycolic acid; retinoid with salicylic acid; both in one product | unit |
| 10 | R-CLASH-01 allowed: retinoid with hyaluronic acid only | unit |
| 11 | An empty routine returns "nothing to check", not an error | unit |
| 12 | A test fails if `routine_rules.py` uses a rule id missing from `safety_rules.py` | unit |
| 13 | Adding a product without a login gives 401; a bad category or time of day, a name outside 1 to 100 characters, or a 13th product is refused | integration |
| 14 | Another user's product cannot be read or deleted (404) | integration |
| 15 | Delete removes the product and the next check no longer shows its findings | integration |
| 16 | The check response has the rule ids, the reason, the products involved, the "could not check" list and whether to offer "Start from scratch" | integration |
| 17 | Deleting the account removes routine items | integration |
| 18 | The add form shows errors and keeps what was typed; an unreadable list shows the notice; the check panel shows reasons and the incomplete note | component |
| 19 | Journey J12: enter a retinoid and an acid, see the warning with the reason and the "Start from scratch" button | e2e |
| 20 | R-CLASH-02: vitamin C morning and retinoid evening is allowed; both in the evening, vitamin C "both", or retinoid "both" fires | unit |
| 21 | R-CLASH-03: benzoyl peroxide and retinoid at the same time fires; morning and evening apart does not | unit |
| 22 | R-LOAD-01: two strong actives at one time of day fire, also inside one product; one at each time of day does not | unit |
| 23 | R-BAL-01: a drying product with no moisturiser fires; with a moisturiser it does not; a moisturiser of unknown ingredients still counts | unit |
| 24 | R-SUN-01: a retinoid or acid with no morning sunscreen fires; with a "both" sunscreen it does not; an evening-only sunscreen still fires | unit |
| 25 | The same pair of products reported by two rules appears once, with both rule ids | unit |
| 26 | A retinoid recognised in an unreadable list still triggers the clash rules, and the product is still listed as "could not check" | unit |
| 27 | With any unknown product, "may a strong active be added" is no | unit |
| 28 | Journey J14: a retinoid serum and no sunscreen shows the sunscreen warning | e2e |
| 29 | Rosemary **oil** matches the pregnancy avoid list; rosemary **extract** does not | unit |
| 30 | Azelaic acid is not tagged as an exfoliating acid; retinyl palmitate is tagged as a retinoid | unit |

## Done checklist

- [ ] Tests 1 to 30 red first, then green; real output pasted in `5-results/slice-3a.md`.
- [ ] The lists and every name added are listed in the result file with their sources; all are marked unsigned.
- [ ] No ingredient list or product name appears in the logs.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Finding a product in the catalogue, warnings about the user's safety answers (3b), advice to replace a product, anything sent to the AI.
