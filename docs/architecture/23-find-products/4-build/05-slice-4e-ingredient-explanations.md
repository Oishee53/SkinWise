# Slice 4e: Ingredient explanations

Needs slice 4a (it can run before 4d). Screen C5 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); decisions D-06 and D-21; the explanation table is separate from the safety lists ([03-domain-model.md](../../03-domain-model.md)).

## Behaviour

1. A result, or a product in the user's routine that is in the catalogue, has an "Ingredients" button. It opens a screen listing every ingredient in label order: what it does (short), a risk note where one exists (with its source), and tags from the safety lists (for example "retinoid").
2. An ingredient on the user's avoid list is marked.
3. An ingredient that is not in our table shows "no verified information". Nothing is guessed.
4. A product without a readable list shows "no readable ingredient list", not a partial list.
5. The text comes from our own reviewed table (about 30 ingredients, chosen from what is most common in the seeded products), each with a source link and a reviewed-on date. It is **not** written by the AI and **never** scraped from EWG, CosDNA or INCIDecoder; the screen may link out to them.
6. Risk notes are information with a source, not a score. A score never decides what is excluded.
7. The table loads at startup. Names are matched through the same cleaning as feature B, plus aliases.

## Files it may touch

```
backend/alembic/versions/ (ingredients, ingredient_aliases)
backend/app/reference/ingredients.yaml    the reviewed table: name, aliases, what it does, risk note, tags, source, reviewed on
backend/app/domain/ingredient_explainer.py   names to explanations (pure)
backend/app/services/ingredient_service.py  reference_loader.py
backend/app/adapters/db/ingredient_repository.py
backend/app/api/product_ingredients.py     GET /api/products/{id}/ingredients
backend/tests/unit/test_ingredient_explainer.py  test_ingredient_table.py
backend/tests/integration/test_product_ingredients_api.py
frontend/src/screens/ingredients.tsx  frontend/src/components/ingredient-row.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/screens/ingredients.test.tsx
e2e/tests/ingredients.spec.ts
docs/architecture/23-find-products/5-results/slice-4e.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A name not in the table gives "no verified information", never an invented text | unit |
| 2 | An unreadable list gives "no readable list", not a partial result | unit |
| 3 | Every table entry has a source link and a reviewed-on date; a missing one fails the test | unit |
| 4 | Name variants and aliases reach the same entry (case, spacing, percentages, brackets) | unit |
| 5 | Safety tags come from the safety lists even when the ingredient is not in the table | unit |
| 6 | An unknown product id gives 404; no login gives 401 | integration |
| 7 | The user's avoid list marks only their own ingredients; another user's list never leaks | integration |
| 8 | The endpoint never calls the AI (the fake model fails the test if it is called) | integration |
| 9 | The screen shows unknown, allergen and tag cases, and a back button to the results | component |
| 10 | Journey: result, Ingredients, back to the result | e2e |

## Done checklist

- [ ] Tests 1 to 10 red first, then green; output pasted in `5-results/slice-4e.md`.
- [ ] The table entries and their sources are listed in the result file, all unsigned until the reviewer signs.
- [ ] A coverage figure after the seed: how many of the ingredient names in stored products are in the table.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

The AI, scraping the three ingredient sites, a safety score.
