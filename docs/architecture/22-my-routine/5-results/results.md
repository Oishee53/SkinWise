# Results: features B, C and D (slices 3a to 7b), built together on 2026-12-20

**Update 2026-12-23:** the browser journeys have now run and pass, and the screens were checked in a browser. See [the audit](../../24-after-you-start/5-results/audit-2026-12-23.md).

Built by an AI session in one pass at the owner's request. **Not reviewed by a person.** Every rule text, keyword list and ingredient explanation is still DRAFT and unsigned. Decisions made while building: [`04-build-decisions-features-b-to-d.md`](../../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md).

This file covers all three features; [`23-find-products/5-results`](../../23-find-products/5-results/results.md) and [`24-after-you-start/5-results`](../../24-after-you-start/5-results/results.md) point here.

## What was built

| Layer | Added |
|---|---|
| Domain (pure code) | ingredient parser and safety lists, matcher and avoid list, routine rules (clash, load, balance, sunscreen, unknown), product filters, R-CUR-01 warnings, patch test and check-in rules, reaction rules and keyword check, AI answer checks, code fallback composer, rule registry, R-DERM-07 in the safety rules (RULES_VERSION 2026-12-20) |
| Database | migrations 0005 (products, routine items, one-patch-test index) and 0006 (searches, recommendations, exclusions, reaction reports, check-ins, AI call log) |
| Services | own routine, replace and from-scratch searches (AI shortlist and compose with code fallback), choose and plan, patch test / start using / stop / start next, reaction reports (sign, typed message, picks, correct, delete and restore), check-ins, AI limits, catalogue loading |
| Adapters | Claude adapter (only SDK importer), deterministic fake AI with a test switch, polite Skinnora fetcher (DRAFT, not run), sample catalogue (34 labelled products) |
| API | routine, products, ingredients, searches, routine items, plans, exclusions, reactions, check-ins, history; gate includes a waiting reaction question; safety form exposes R-DERM-07 |
| Screens | signed-in shell with "Having a reaction?" on every view and a check-in banner; my routine, add own product, results, ingredients, reaction, check-in, history; R-DERM-07 in the safety form |
| Tools | `make seed`, `scripts/skinwise.ps1` (Windows runner), test tools `age-data` (scope all) and `ai-mode` |

## Test runs (real output, Docker)

```
backend  (docker compose -p skinwise-test --profile test run --rm api-test)
         ruff check: All checks passed!   ruff format: 101 files already formatted
         mypy: Success: no issues found in 102 source files
         ============================= 370 passed in 41.25s =============================
frontend (web-test: eslint, prettier, tsc, vitest)
         Test Files 11 passed (11)   Tests 83 passed (83)
```

Before these changes the baseline was 297 backend and 76 frontend tests passing.

Found by the new tests and fixed:

- The search offered a drying cleanser to an empty routine that "choose" then refused (R-BAL-01). The search now applies the same rules (decision B-07).
- `test_the_rule_list_is_the_one_in_the_design` failed on the new R-DERM-07 rule: expected, the test was updated to the new design list.

## Not done or not verified

- **Browser journeys (e2e) did not run.** The run stopped with `No space left on device`: drive C:, where Docker Desktop keeps its disk, was 100 % full (0 bytes free) while the Playwright image downloaded. The new specs (`e2e/tests/journeys-b-to-d.spec.ts`) and the updated `j3-mole.spec.ts` are written but **never executed**.
- The dev stack (`docker compose up`) could not start for the same reason, so the screens were not checked in a real browser.
- The Skinnora fetcher was never run against the real site (it could not be inspected); its category addresses and page parsing are DRAFT.
- The Claude adapter was type-checked against `anthropic==2.23.0` but never called (no key, and tests must not call the real AI).
- No person reviewed the code or the wording.
