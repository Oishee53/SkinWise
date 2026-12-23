# 08 Implementation roadmap

**Status: draft (Phase 4). The build order in section 2 was accepted by the owner on 2026-12-09 (D-25); the supervisor's "go" was received (D-30). All slices were built by 2026-12-20 and audited on 2026-12-23 ([results](24-after-you-start/5-results/audit-2026-12-23.md)); this page is kept as the plan.** The slice plans are in the `4-build/` folder of each feature: [A](21-safety-base/4-build/README.md), [B](22-my-routine/4-build/README.md), [C](23-find-products/4-build/README.md), [D](24-after-you-start/4-build/README.md). Sizes are my guesses and do not include reviews, Docker verification or fixing.

## 1. All slices

| Slice | Feature | Needs | Gives the user | Journeys | Days |
|---|---|---|---|---|---|
| 1 Docker skeleton | A | | Proves Docker, tests and browser test | | 1.5 |
| 2a Account and age gate | A | 1 | Sign up, log in, under 18 turned away | J4 | 1 |
| 2b Safety check | A | 2a | Safety questions, stop screens, the gate | J2, J3 | 2.5 |
| 2c Skin profile | A | 2a | Skin details, climate, allergies, budget | | 1 |
| 3a Routine entry and routine check | B | 2c | Enter products, all routine rules | J12, J14 | 2.5 |
| 3b Catalogue lookup and warnings | B | 3a, 2b, 4a (built after 7b, D-25) | Search by name, "ask your doctor" warnings | J12, J15 | 1.5 |
| 4a Product data | C | 3a | Real Korean products in the catalogue | | 2 |
| 4b Replace, without AI | C | 4a | Up to 3 safe products by price | J5, J6, J7 | 2 |
| 4c Choose and exclude | C | 4b | Choose (starts patch test), never show again | J1 (part) | 1.5 |
| 4d AI shortlist | C | 4b | AI order and reasons | J1, J8 | 1.5 |
| 4e Ingredient explanations | C | 4a | What each ingredient does | | 1.5 |
| 5a Routine from scratch | C | 4b, 4c, 4d | A whole compatible routine | J13 (part) | 2.5 |
| 5b Start the routine | C | 4c, 5a, 6a, 7a, 7b | Start one product at a time, plan unlocking | J13 | 1.5 |
| 6a Patch test and start | D | 4c | Tracker, safety re-check, start using, stop, test tool | | 2 |
| 6b Reaction report | D | 6a | Pick-list reports, warning signs, undo, reacted products never suggested | J9, J10 | 2.5 |
| 6c Typed reaction chat | D | 6b, 4d | Type what happened | J9, J10 typed | 2 |
| 7a Check-in | D | 6b | Follow-up, one new product at a time | J11 | 1.5 |
| 7b Alternative and full loop | D | 7a, 4b | "Find another", whole loop | J16 | 1 |
| | | | **Total** | | **31.5** |

Only these pairs share no data and could be built independently: 2b and 2c, 4d and 4e, 6c and 7a. They still edit the same routes and menus, so with one builder they are done one after the other.

## 2. Two orders

**Old order (D-18), replaced by D-25:** 1, 2a, 2b, 2c, 3a, 3b, 4a, 4b, 4c, 4d, 4e, 5a, 5b, 6a, 6b, 6c, 7a, 7b.
Its problem: the first moment the whole loop works (find, patch test, report, check-in) is the last day. If time runs out earlier, you have a search but no patch test or reaction handling, which is the safety half of the product.

**The order to follow (D-25, accepted; slice 3b moved after the loop on 2026-12-09):** build the whole loop first, with price order and no AI, then add the extras. In slice numbers: 1, 2a, 2b, 2c, 3a, 4a, 4b, 4c, 6a, 6b, 7a, 7b, 3b, 4e, 4d, 6c, 5a, 5b.

| Day (cumulative) | Slice | You can then show |
|---|---|---|
| 1.5 | 1 | Docker runs |
| 2.5 / 5 / 6 | 2a, 2b, 2c | Account, safety questions and gate, profile (**feature A complete**) |
| 8.5 | 3a | Routine entry and the full routine check |
| 10.5 / 12.5 / 14 | 4a, 4b, 4c | Real products, replace search, choose |
| 16 / 18.5 | 6a, 6b | Patch test, start using, reaction report with pick lists |
| 20 / **21** | 7a, 7b | Check-in and alternative: **the whole loop works, without AI** |
| 22.5 | 3b | Search by name, "ask your doctor" warnings (**feature B complete**) |
| 24 | 4e | Ingredient explanations |
| 25.5 | 4d | AI shortlist (first real AI use; API key needed) |
| 27.5 | 6c | Typed reaction chat |
| 30 / 31.5 | 5a, 5b | Routine from scratch |

Everything after day 21 can wait without breaking the loop. The "ask your doctor" warnings (3b) are needed before any real user.

**Cut order if late** (the only cut list; the first two are already in D-18):

1. From-scratch routine drops to cleanser, moisturiser and sunscreen (5a, 5b smaller).
2. Typed reaction chat becomes pick lists (6c).
3. Ingredient table shrinks from about 30 to the 15 most common ingredients (4e).
4. The AI shortlist (4d) waits; replace works with price order and code reasons.
5. From-scratch (5a, 5b) waits entirely.

Things that move with this order:

- Tests that need a later slice wait for it: reaction history in a from-scratch routine (from 5a), plan order after a stop (from 5b).
- The AI key is needed from 4d.
- All routine rules are built in 3a (D-27). Until 3b there are no "ask your doctor" warnings (R-CUR-01) and no search by name.
- The products table is created in 4a, because 3b now comes after it.

## 3. Time

From 13 December to 31 December is 19 days if you work every day, about 16 with one rest day a week. With the preloaded catalogue (D-28) the accepted order reaches the working loop at 21 days, and the total with everything is 31.5. So **the loop still does not fit**, before reviews and fixing. The remaining cuts that need your decision are in [design review 2](20-skinwise-mvp/3-decisions/03-design-review-2.md), section D. Another way to gain time:

1. Ask the supervisor whether 31 December is firm and whether a loop without AI and without from-scratch routine counts as version 1 (added to question 2).

The safety gate, the exclusion lists and the tests for them are never cut.

## 4. How each slice is built (Phases 6 to 10)

1. Write the failing tests, error cases first, and paste the real red output.
2. Write the code until they pass, then tidy. Touch only the listed files.
3. Review (Phase 7): independent reviewers for security, correctness and test quality; I check each finding before applying it.
4. Verify in Docker (Phase 8): `make test` after a no-cache rebuild, lint and types.
5. Run and browser tests (Phase 9): `make e2e` for the slice's journeys.
6. Docs and close (Phase 10): results in `5-results/`, docs updated, a report of every folder touched and not touched.

I ask before each **feature** starts coding (not before every slice) unless you say you want to be asked each time. I never commit or push; you review and commit.

## 5. Before the first line of code

| Who | What |
|---|---|
| You | Review and commit the planning documents |
| You | Send the question list to the supervisor (reply due 12 December) |
| Supervisor | Answers, a named medical reviewer, one written "go" for all four features |
| You | Say "start coding" |
| You | Move the repo into WSL (`~/projects/skinwise`); once slice 1 has created `.env.example`, copy it to `.env` |
| You | Approve the Skinnora category map and Korean brand list (slice 4a) |
| You | Claude Console spend limit and API key in `.env` (before 4d) |

## 6. Risks by slice

| Slice | Risk | What reduces it |
|---|---|---|
| 2b | The safety rules are unsigned and wording is draft | Tests on every branch; reviewer signs before real users |
| 3a | Some routine rules are only partly sourced | Findings show rule ids; reviewed before real users |
| 4a | The real site's pages are unknown | Step 0: look first, approve the lists, then parse |
| 4a, 4b | The catalogue goes out of date if `make seed` is not run | Run it weekly and before a demo; search then says product information is unavailable |
| 4d | The exact SDK call for structured output with fallback is unverified | Step 0 in the slice: check the docs first |
| 4e, 6b, 6c | Medical text and keyword lists need sign-off | Listed in each result file for the reviewer |
| 6c | An AI misreading a message | Fixed sets, explicit safety question, pick-list fallback |
| All | More work than days | The accepted order and the cut list above |

## 7. Journeys by slice

J1: 4b, 4c, 4d. J2, J3: 2b. J4: 2a. J5, J6, J7: 4b. J8: 4d. J9, J10: 6b, then typed in 6c. J11: 7a. J12, J14: 3a. J13: 5a, 5b. J15: 3b. J16: 7b.
