# Slice 4b: Replace, without AI

Needs slice 4a. Flow 4 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); the 9-step pipeline in [02-system-architecture.md](../../02-system-architecture.md). This slice does steps 1 to 6 in code and shows the results in price order.

## Behaviour

1. On the routine screen the user presses "replace this product" (or "add a category"). `POST /api/searches` runs a `REPLACE` search for one category and answers with the result.
2. The server checks the safety gate, that a profile exists, and that the replaced item is the user's own and is a cleanser, moisturiser, sunscreen or targeted product. A toner or essence cannot be replaced yet; the screen says so.
3. The search runs inside the request and reads only the database (D-28): no background task, no polling, no request to the shop. The screen shows a loading state and disables the button.
4. Steps: load constraints; take **every** stored product of the category; **hard filters** (Korean brand, in stock, within budget, avoid list R-ALG-01 including named allergens, safety exclusions R-PREG, R-ISO, R-RX, R-PROC, R-COND; hydroquinone for every user, R-HQ-01); **ingredient check** (R-ING-01, unreadable or stale list excluded); **history** (drop excluded products, and products with a reaction report, R-HIST-01, from feature D later; a typed product is matched by its normalised name); **fit filter** (drop candidates that **add** a routine rule break with the products being kept, using all of feature B's rules; with an unknown kept product, drop every candidate with a strong active, R-UNK-01).
5. Result: up to 3 products ordered by lowest price (when the pregnancy rules apply: mineral sunscreens first, then products with a preferred ingredient, then price, with the R-PREG-04 text), each with a code-written "why it passes" and fixed cautions (patch test first). Labelled "ordered by price".
6. Outcomes: `DONE`, `NO_MATCH` ("no safe match within your limits"; suggests changing budget or category only, never an allergy or safety limit), `FAILED` ("product information is unavailable": no product of the category has a current price and a current readable list).
7. Each run stores the assessment id and the profile version. If either changes, the result shows as expired.
8. 10 searches per user per hour. A run is saved only when the search finishes, so an error leaves nothing half done.

## Files it may touch

```
backend/alembic/versions/ (search_runs, recommendations)
backend/app/domain/product_filters.py     hard filters, ingredient check, ordering (pure)
backend/app/domain/fit_filter.py          candidate against kept products (uses routine_rules)
backend/app/services/search_service.py    the pipeline
backend/app/adapters/db/search_repository.py  exclusion_repository.py (read only here)
backend/app/api/searches.py  backend/app/api/deps.py (gate)
backend/tests/unit/test_product_filters.py  test_fit_filter.py
backend/tests/integration/test_searches_api.py
frontend/src/screens/results.tsx  frontend/src/components/product-card.tsx
frontend/src/screens/routine.tsx  frontend/src/api/schema.d.ts (regenerated)
frontend/src/screens/*.test.tsx for the screens above
e2e/tests/j5-avoid-fragrance.spec.ts  j6-pregnant.spec.ts  j7-no-catalogue.spec.ts  j1-replace-cleanser.spec.ts
Makefile                                  e2e: J7 on an empty catalogue, then seed fake products, then the rest
docs/architecture/23-find-products/5-results/slice-4b.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | No assessment, a stop, a proceed older than 12 hours, or one from another session: 403 and a next step | integration |
| 2 | No profile: 409 with "fill in your profile" | integration |
| 3 | Another user's item or search: 404; replacing a toner or essence is refused with the message | integration |
| 4 | The eleventh search in an hour is refused | integration |
| 5 | A non-Korean brand, out of stock, over budget, or an excluded product never passes | unit |
| 6 | An avoid-list ingredient never passes, including "fragrance" with the named EU allergens | unit |
| 7 | Each safety exclusion removes the right products (pregnant or skipped; isotretinoin; prescription; procedure; eczema or rosacea; other condition); a hydroquinone product never passes, even for a user with no cautions | unit |
| 8 | An unreadable, missing, or stale list never passes (R-ING-01) | unit |
| 9 | A candidate that adds a break of any routine rule never passes, while a break the kept routine already has does not empty the result; the replaced product and products already in the routine are not offered | unit |
| 10 | The order is lowest price first, ties by name; with the pregnancy rules, mineral sunscreens first, then preferred ingredients, and the preference never brings back an excluded product | unit |
| 11 | Every stored product of the category is filtered, and the search makes no request to the shop | integration |
| 12 | An unexpected error returns the standard error, saves no run, and logs without health data | integration |
| 13 | An empty catalogue, one that is too old, or one with no readable list gives `FAILED`, never `NO_MATCH` | integration |
| 14 | Nothing passes: `NO_MATCH` with a suggestion that never mentions allergy or safety limits | integration |
| 15 | A search whose assessment or profile version has changed shows as expired | integration |
| 16 | Loading, results, `NO_MATCH`, `FAILED`, error and "expired" states | component |
| 17 | Journeys J5 (avoid fragrance), J6 (pregnant: nothing excluded appears; preferred products first), J7 (empty catalogue), and the replace part of J1 | e2e |
| 18 | With an unknown product kept, no candidate with a strong active passes (R-UNK-01) | unit |
| 19 | A product whose normalised name matches a reported or excluded typed product never passes | unit |

## Done checklist

- [ ] Tests 1 to 19 red first, then green; output pasted in `5-results/slice-4b.md`.
- [ ] The account-deletion test also covers searches and recommendations.
- [ ] The history step is wired to a function that returns no reports until feature D.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

The AI, reasons written by a model, choosing, excluding, ingredient explanations, a from-scratch search.
