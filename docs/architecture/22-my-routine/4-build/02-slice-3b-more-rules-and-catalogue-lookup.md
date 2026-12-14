# Slice 3b: Catalogue lookup and warnings about current products

Needs slice 3a, feature A (it reads the safety answers and the profile) and slice 4a (the products table and the seeded products). **Built after the whole loop, after slice 7b (D-25).** The routine rules are all in slice 3a (D-27). Rules in [05-guardrails-and-security.md](../../05-guardrails-and-security.md).

## Behaviour

1. The user can search the catalogue by name when adding a product. Choosing one fills in its stored ingredient list (unreadable means unknown). If nothing is found, the user pastes a list or adds by name, as in 3a.
2. The "replace a product" and "add a category" buttons already work (slice 4b); they stay on the routine screen.
3. **R-CUR-01 (D-24):** a separate section, "Ask your doctor or pharmacist", lists current products that contain something the user's newest safety answers exclude, or something on their avoid list. For example: the user said they are pregnant and a serum contains retinol.
   - A current product with hydroquinone is listed for every user, with or without safety answers (R-HQ-01).
   - The text never tells the user to stop and never diagnoses. A skipped answer reads "you did not answer, so we assume yes".
   - It uses the newest assessment whatever its age, and says which date it is based on. With no assessment, or when the newest is a stop, it says "answer the safety questions again to see these".
   - "Acid" in these rules means both the exfoliating acid and the salicylic acid lists (the reviewer confirms). Only ingredient tags trigger a warning, not a product's category.
   - The avoid list is matched on normalised names. A "fragrance" entry also matches the named EU allergens. A typed entry that is not recognised matches exact text only.
   - Unknown products are not warned about; they stay in "could not check".
   - Done in code, with the safety answers staying in our database (never sent to the AI).

## Files it may touch

```
backend/app/domain/safety_rules.py         add R-CUR-01
backend/app/domain/current_product_warnings.py   R-CUR-01: exclusions and avoid list against current products (pure)
backend/app/services/routine_service.py    catalogue pick, reads the newest assessment and the profile
backend/app/adapters/db/product_repository.py   add name search to the repository from 4a; no fetching
backend/app/adapters/db/assessment_repository.py  profile_repository.py   read only, from slices 2b and 2c
backend/app/api/products.py                GET /api/products?name=
backend/app/api/routine.py
backend/tests/unit/test_current_product_warnings.py
backend/tests/integration/test_products_api.py  test_routine_api.py  test_current_product_warnings_api.py
backend/tests/fixtures/products.py         hand-made products, never a real shop
frontend/src/screens/add-own-product.tsx  frontend/src/components/product-search.tsx
frontend/src/components/routine-check.tsx  frontend/src/components/ask-professional-warnings.tsx
frontend/src/screens/routine.tsx
frontend/src/api/schema.d.ts (regenerated)
frontend/src/components/product-search.test.tsx  frontend/src/components/routine-check.test.tsx
frontend/src/components/ask-professional-warnings.test.tsx
e2e/tests/j12-by-name.spec.ts  e2e/tests/j15-pregnant-retinol.spec.ts
docs/architecture/22-my-routine/5-results/slice-3b.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A search query over 100 characters or an empty one is refused | integration |
| 2 | `%` and `_` in the query are matched as letters, not as wildcards | integration |
| 3 | A match ignores capitals and finds part of a name; no match gives an empty list, not an error; at most 10 results | integration |
| 4 | Choosing a catalogue product uses its stored ingredients; one without readable ingredients becomes unknown | integration |
| 5 | The search needs a login | integration |
| 6 | The search box shows no result, a loading state and a failure; the user can fall back to paste or name only | component |
| 7 | R-CUR-01 with no assessment, a newest assessment that is a stop, or no profile: no crash, and a note to answer the safety questions again; a hydroquinone product is still warned about | unit |
| 8 | R-CUR-01 per exclusion: a retinoid or hydroquinone product (pregnancy, or skipped); salicylic acid, an exfoliating acid, benzoyl peroxide or a pregnancy avoid ingredient (pregnancy); retinoid or either acid (isotretinoin in the last 12 months); any strong active (prescription, procedure, other condition); retinoid, either acid or fragrance (eczema or rosacea). A hydroquinone product is warned about for a user with no cautions at all. A plain product is never warned about | unit |
| 9 | A skipped answer gives the "you did not answer" wording; the mineral sunscreen preference gives no warning | unit |
| 10 | Avoid list: matches on normalised names; "fragrance" also matches the named EU allergens; an unrecognised typed entry matches exact text only (so "alcohol" does not match "cetyl alcohol") | unit |
| 11 | An unknown product gets no R-CUR-01 warning and stays in "could not check" | unit |
| 12 | No warning text tells the user to stop or names a diagnosis | unit |
| 13 | The newest assessment is used even when older than 12 hours or from another session, and the date is shown; an assessment from an older rules version is re-evaluated with the current rules | integration |
| 14 | One user never sees warnings built from another user's answers; a forced error leaves no safety answers in the log | integration |
| 15 | The "Ask your doctor or pharmacist" section is separate from the clashes, is hidden when empty, and shows the note when there is nothing to base it on | component |
| 16 | Journey J12 again, choosing the products by name from fixture data | e2e |
| 17 | Journey J15: say pregnant, enter a retinol serum, see the warning without a "stop" instruction | e2e |

## Done checklist

- [ ] Tests 1 to 17 red first, then green; output pasted in `5-results/slice-3b.md`.
- [ ] A product picked from the catalogue triggers the routine rules of 3a on its stored ingredients (shown in the result file).
- [ ] The R-CUR-01 warning wording is listed in the result file for the reviewer.
- [ ] Feature B as a whole: J12, J14 and J15 pass together.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Fetching products from Skinnora (feature C), the ingredient explanations, replacing a product, the AI.
