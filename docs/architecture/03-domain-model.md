# 03 Domain model

```mermaid
erDiagram
  USER ||--o| SKIN_PROFILE : has
  USER ||--o{ SAFETY_ASSESSMENT : answers
  USER ||--o{ SEARCH_RUN : starts
  SEARCH_RUN ||--o{ RECOMMENDATION : returns
  PRODUCT ||--o{ RECOMMENDATION : "appears in"
  USER ||--o{ ROUTINE_ITEM : uses
  PRODUCT ||--o{ ROUTINE_ITEM : "is"
  USER ||--o{ REACTION_REPORT : reports
  ROUTINE_ITEM ||--o{ CHECK_IN : "followed by"
  INGREDIENT ||--o{ INGREDIENT_ALIAS : "also called"
  USER ||--o{ SESSION : "logs in"
  USER ||--o{ PRODUCT_EXCLUSION : excludes
  PRODUCT ||--o{ PRODUCT_EXCLUSION : "is"
```

## Entities

| Entity | Main fields | Sensitive |
|---|---|---|
| User | email, password hash, age band, failed-login count, created | yes |
| SkinProfile | skin type, acne-prone, dehydrated, sensitive, top goal, other concerns, climate, air-conditioning, avoid list, budget, version | some |
| SafetyAssessment | answers, outcome, fired rule ids, rules version, session id, time | **health data** |
| Product | source link, name, brand, category, price, stock, ingredient text, parsed ingredients, price fetched at, ingredients fetched at | no |
| Ingredient | INCI name, what it does, note, risk note, tags, source link, reviewed on | no |
| IngredientAlias | other name that means the same ingredient | no |
| Session | token hash, user, created, expires | yes |
| SearchRun | mode, category, assessment id, profile version, step, status, failure reason, time | some |
| Recommendation | category, rank, reason, caution, "AI used" yes or no (the past-reaction warning is read from the reports when shown) | no |
| RoutineItem | source (the user's own, or chosen in the app), category, time of day, product (optional), typed name and ingredient list for own products, status, order in plan, patch test start, in use since | some |
| ProductExclusion | user, product, reason (user chose, stopped, or red-flag reaction), time | some |
| ReactionReport | typed message, product (empty until known), item's earlier status, symptoms, onset, strength, eased after washing, red flag yes or no, time | **health data** |
| CheckIn | due date, answered at, answer choice, details | **health data** |

## Fixed value sets

| Name | Values |
|---|---|
| AgeBand | `18-49`, `50+` (under 18 is never stored) |
| Outcome (strongest first) | `EMERGENCY`, `SEE_DERMATOLOGIST`, `PROCEED_WITH_CAUTION`, `PROCEED` |
| RoutineMode | `REPLACE`, `SCRATCH` |
| Category | `CLEANSER`, `MOISTURISER`, `SUNSCREEN`, `TARGETED`; `OTHER` for the user's own toner, essence and so on |
| TimeOfDay | `MORNING`, `EVENING`, `BOTH` |
| IngredientTag | `RETINOID`, `EXFOLIATING_ACID`, `HYDROQUINONE`, `BENZOYL_PEROXIDE`, `FRAGRANCE`, `MINERAL_UV_FILTER` |
| SearchStatus | `RUNNING`, `DONE`, `NO_MATCH`, `FAILED` |
| RoutineStatus | `PLANNED`, `PATCH_TESTING`, `IN_USE`, `STOPPED` |

## Rules that always hold

1. Search, choose and start need [the safety gate](05-guardrails-and-security.md): the newest assessment is `PROCEED` or `PROCEED_WITH_CAUTION`, from this session, under 12 hours old.
2. The strongest fired outcome wins.
3. A recommendation points only to a product with parsed ingredients that are within the cache age limits.
4. A user has at most one routine item in `PATCH_TESTING`.
5. A product with a saved reaction is never shown without its warning (R-HIST-01).
6. Deleting a user deletes every row that belongs to them.

## Routine item changes

| From | To | Only when |
|---|---|---|
| (new, the user's own product) | `IN_USE` | The user says they already use it |
| (new, from a recommendation) | `PLANNED` or `PATCH_TESTING` | Gate passes. A from-scratch plan creates the later steps as `PLANNED` |
| `PLANNED` | `PATCH_TESTING` | Gate and filters pass again; no other item is being tested; the step before it has had its check-in |
| `PATCH_TESTING` | `IN_USE` | Gate passes; at least 7 days since the test began |
| `PLANNED`, `PATCH_TESTING` or `IN_USE` | `STOPPED` | Always allowed; a reaction on this item does it |

`STOPPED` is final, with one exception: correcting a reaction report that named the wrong product returns that item to its earlier status. Any other change is refused. When a replacement reaches `IN_USE`, the product it replaces becomes `STOPPED`. Until then the screen tells the user to stop the old one first if it is causing a problem.

## Ingredient knowledge table

C5 text comes from the reviewed `Ingredient` table, not from the AI (D-06). It starts with the 30 or so ingredients most common in the cached products, each with a source, and grows later. An ingredient not in the table shows "no verified information". This table is for explanation only: exclusions use [the ingredient safety lists](05-guardrails-and-security.md).
