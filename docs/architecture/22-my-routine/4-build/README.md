# Feature B build plan (Phase 4 draft)

**Status: draft. No code and no tests are written until your "start coding".** The supervisor's written "go" was received (D-30). Needs feature A (slices 1, 2a, 2b, 2c) finished first. Slice 3b also needs slice 4a of feature C.

Slice 3 from the build order (D-18) was too big for one slice, so it is cut in two. Each part still goes from input to a visible result.

| Slice | Gives the user | Journeys | Rough size (a guess) |
|---|---|---|---|
| [3a Routine entry and routine check](01-slice-3a-routine-entry-and-first-check.md) | Enter products by pasting ingredients or by name; see an ingredient-based check with all routine rules and "could not check" | J12, J14 | 2.5 days |
| [3b Catalogue lookup and warnings about current products](02-slice-3b-more-rules-and-catalogue-lookup.md) | Finding a product by name, "ask your doctor or pharmacist" warnings (D-24) | J15, J12 by name | 1.5 days |

Order within this feature: 3a then 3b. **By D-25 slice 3b is built after the whole loop (after slice 7b)**, because it is the cheapest to postpone; 3a comes right after feature A. Both change the same routine screen, so they are not built at the same time. See the [roadmap](../../08-implementation-roadmap.md).

## Rules for every slice

Same as feature A: tests first with error cases first, everything in Docker, only the files listed, no commit or push by the AI, results in `../5-results/`, docs updated, report of folders touched and not touched.

## Things to know

- **Slice 3a has no catalogue.** You enter products by pasting ingredients or by name only. Finding a product by name comes in 3b, which is built after slice 4a has created the products table and seeded real products; tests still use hand-made fixtures.
- **All routine rules are built in 3a** (D-27), so the replace search and the choose check use all of them from the start.
- **All routine findings are warnings for the user's current routine.** "Block" only means SkinWise would never suggest that combination (used by feature C). Nothing here changes the user's routine.
- Some routine rules are only partly sourced (R-CLASH-02, R-CLASH-03, R-LOAD-01, R-BAL-01; see [09-safety-sources.md](../../09-safety-sources.md)). The slice shows each finding with its rule id so the reviewer can check it.
- Where the routine rules live: the list of all rules (id, source, sign-off) stays in `safety_rules.py` (D-12); the code that checks a routine is in `routine_rules.py`; a test fails if the second uses an id the first does not have.
- Ingredient names in the lists are drafted during slice 3a from named public sources and are unsigned until the reviewer signs them.

## Numbers I chose (please check)

| Choice | Value |
|---|---|
| Products in a routine | at most 12 |
| Product name | 1 to 100 characters |
| Pasted ingredient list | at most 3000 characters and 120 names |
| Catalogue search | query at most 100 characters, at most 10 results |
| Pasted list counts as readable | at least 5 names, no "..." and no "etc." (from the design) |

## Warnings about products already in use (D-24, rule R-CUR-01)

The owner decided on 2026-12-09 that the check also warns when a product the user already uses contains something their safety answers or avoid list exclude (for example, pregnant and a serum with retinol). It is in slice 3b, shows "ask your doctor or pharmacist", never says stop, and uses the safety answers only inside our own code. The reviewer should approve the wording (question 10).
