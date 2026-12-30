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
| SearchRun | mode, category, the item being replaced (REPLACE only, optional), assessment id, profile version, status, failure reason, time | some |
| Recommendation | category, rank, reason, caution, "AI used" yes or no | no |
| RoutineItem | source (the user's own, or chosen in the app), category, time of day, product (optional), typed name and ingredient list for own products, the item it replaces (optional), status, order in plan, patch test start, in use since | some |
| ProductExclusion | user, product (or the normalised name of a typed product), reason (user chose, stopped, or red-flag reaction), time | some |
| ReactionReport | typed message, product (empty until known), normalised name of a typed product, item's earlier status, symptoms, onset, strength, eased after washing, red flag yes or no, safety question waiting yes or no, time | **health data** |
| CheckIn | due date, answered at, answer choice, details | **health data** |
| Chat | title (the first question), created, last used | **health data** (the user can type anything) |
| ChatTurn | number in the chat, question, kind of answer, answer, steps, its saved searches, how many more passed, reaction report (optional), time | **health data** |

## Fixed value sets

| Name | Values |
|---|---|
| AgeBand | `18-49`, `50+` (under 18 is never stored) |
| Outcome (strongest first) | `EMERGENCY`, `SEE_DERMATOLOGIST`, `PROCEED_WITH_CAUTION`, `PROCEED` |
| RoutineMode | `REPLACE`, `SCRATCH` |
| Category | `CLEANSER`, `MOISTURISER`, `SUNSCREEN`, `TARGETED`; `OTHER` for the user's own toner, essence and so on |
| TimeOfDay | `MORNING`, `EVENING`, `BOTH` |
| IngredientTag | `RETINOID`, `EXFOLIATING_ACID`, `SALICYLIC_ACID`, `HYDROQUINONE`, `BENZOYL_PEROXIDE`, `VITAMIN_C`, `DRYING_CLEANSING_AGENT`, `FRAGRANCE`, `MINERAL_UV_FILTER`, `PREGNANCY_AVOID`, `PREGNANCY_PREFERRED` (one per ingredient safety list; the last two were added 2026-12-13 for R-PREG-03 and 04) |
| SearchStatus | `DONE`, `NO_MATCH`, `FAILED` |
| RoutineStatus | `PLANNED`, `PATCH_TESTING`, `IN_USE`, `STOPPED` |

## Rules that always hold

1. Search, choose and start need [the safety gate](05-guardrails-and-security.md): the newest assessment is `PROCEED` or `PROCEED_WITH_CAUTION`, from this session, under 12 hours old, and no typed warning sign is waiting for an answer.
2. The strongest fired outcome wins.
3. A recommendation points only to a product with parsed ingredients that are within the age limits.
4. A user has at most one routine item in `PATCH_TESTING`, and gets one new product at a time (R-ONE-01).
5. A product with a saved reaction is never suggested (R-HIST-01). No product with hydroquinone is ever suggested (R-HQ-01).
6. Deleting a user deletes every row that belongs to them. Their AI calls stay in the count for the daily limit (job, result and time), without saying whose they were.

## Routine item changes

| From | To | Only when |
|---|---|---|
| (new, the user's own product) | `IN_USE` | The user says they already use it |
| (new, from a recommendation) | `PLANNED` or `PATCH_TESTING` | Gate passes. A from-scratch plan creates the later steps as `PLANNED` |
| `PLANNED` | `PATCH_TESTING` | Gate and filters pass again; no other item is being tested; every step before it has had its first check-in or is `STOPPED` |
| `PATCH_TESTING` | `IN_USE` | Gate passes; at least 7 days since the test began; the safety re-check passes (exclusions, avoid list, reports, clash rules) |
| `PLANNED`, `PATCH_TESTING` or `IN_USE` | `STOPPED` | Always allowed; a reaction on this item does it |

`STOPPED` is final, with one exception: correcting or deleting a reaction report **without** a warning sign returns the item that report stopped to its earlier status (it stays `STOPPED` if that would make a second patch test). Any other change is refused. When a replacement reaches `IN_USE`, the product it replaces becomes `STOPPED`. Until then the screen tells the user to stop the old one first if it is causing a problem.

## Ingredient knowledge table

C5 text comes from the reviewed `Ingredient` table, not from the AI (D-06). It starts with the 30 or so ingredients most common in the stored products, each with a source, and grows later. An ingredient not in the table shows "no verified information". This table is for explanation only: exclusions use [the ingredient safety lists](05-guardrails-and-security.md).
