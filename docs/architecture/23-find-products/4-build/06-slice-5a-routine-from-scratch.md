# Slice 5a: Routine from scratch

Needs slices 4b to 4d (4e is not needed). Flow 4 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); steps 7 to 9 in [02-system-architecture.md](../../02-system-architecture.md); decisions D-15, D-20.

## Behaviour

1. "Start from scratch" starts a `SCRATCH` search. Steps 2 to 6 run for four categories: cleanser, moisturiser, sunscreen and one targeted product that follows the user's top goal. With safety answers that allow no targeted actives (prescription, procedure, other condition), the targeted slot is left out and the routine is basics only.
2. One `shortlist` call per category, in parallel (up to 4 calls).
3. One `compose_routine` call picks one id per category from each category's top 3 and writes "why these work together" (labelled "AI explanation"). It can only pick from what code passed it.
4. **Step 9, code check on the finished routine** using feature B's rules (R-CLASH-01 to 03, R-LOAD-01, R-BAL-01, R-SUN-01) and R-HIST-01 (a product with a past reaction is never in a from-scratch routine). A cleanser without drying ingredients is preferred next to a drying targeted product.
5. If the routine breaks a rule, compose is retried **once**, naming the problem. If it fails again, or the AI is unavailable, code picks the **cheapest compatible set** from the first 5 candidates of each category, labelled "chosen without AI". If no set is compatible, a category is left empty and the screen says why.
6. Code sets the time of day for each product (see the README), and the sunscreen is listed before the targeted product.
7. A category with nothing safe shows an empty slot and the reason; the rest of the routine is still returned.
8. Up to 6 AI calls per search. They count toward the same limits as 4d.

## Files it may touch

```
backend/app/domain/routine_composer.py    code picks, time of day, the compatible-set search (pure)
backend/app/domain/compose_check.py       validate the compose answer against its input (pure)
backend/app/adapters/llm.py  fake_llm.py   add the compose job
backend/app/services/search_service.py    scratch mode: four categories in parallel, steps 7 to 9
backend/app/api/searches.py
backend/tests/unit/test_routine_composer.py  test_compose_check.py
backend/tests/integration/test_scratch_search.py
frontend/src/screens/routine-result.tsx  frontend/src/components/routine-slot.tsx
frontend/src/screens/home.tsx  frontend/src/api/schema.d.ts (regenerated)
frontend/src/screens/routine-result.test.tsx
e2e/tests/j13-scratch-plan.spec.ts  j13-one-shortlist-fails.spec.ts
docs/architecture/23-find-products/5-results/slice-5a.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | A compose answer with an id not in the input, a duplicate, a missing category, or a product outside the top 3 is rejected | unit |
| 2 | Compose fails, times out or is refused: code picks the cheapest compatible set, labelled | integration |
| 3 | Compose breaks a rule: retried once with the problem named; a second break falls back to code | integration |
| 4 | The code-picked set breaks no routine rule; when no set is compatible, a category is left empty with its reason | unit |
| 5 | A product with a past reaction is never in the routine; a non-Korean or filtered product never is | unit |
| 6 | One shortlist fails: that category uses price order with the banner and the others carry on | integration |
| 7 | Safety answers that allow no targeted actives give a basics-only routine without a targeted slot | unit |
| 8 | Time of day: retinoid, acid or benzoyl peroxide evening; vitamin C morning; sunscreen morning; the rest both | unit |
| 9 | At most 6 AI calls; the call limits fall back as in 4d; no safety answers in any payload | integration |
| 10 | The compose payload holds only each category's top 3, and shop text only as data | unit |
| 11 | The result screen shows four slots, an empty slot with its reason, the banners and "AI explanation" labels | component |
| 12 | Journey J13, first part: a compatible routine appears; and a run where one shortlist fails | e2e |

## Done checklist

- [ ] Tests 1 to 12 red first, then green; output pasted in `5-results/slice-5a.md`.
- [ ] The AI quality check (10 profiles) includes the compose job; results added to `5-results/ai-quality.md`.
- [ ] A table in the result file shows each routine rule firing in a test on a composed routine.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Starting the products (5b), patch test progress and check-ins (feature D).
