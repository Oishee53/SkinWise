# Feature C: Find products

The user presses "replace a product" or "start from scratch". SkinWise finds Korean products, filters them by code, lets the AI order them, checks the routine, and explains every ingredient. The biggest and riskiest feature.

Build slices (D-18): **4** replace a product, with ingredient explanations; **5** routine from scratch (chosen products start one at a time). Needs feature A and slice 3a of feature B (slice 3b is built later, D-25). Cut into seven slices in the [build plan](4-build/README.md).

## What this feature uses

| Topic | Where it is written |
|---|---|
| Flow 4 (search) and the choosing part of flow 5 | [01-flows.md](../20-skinwise-mvp/2-design/01-flows.md) |
| 9-step pipeline, AI jobs `shortlist` and `compose_routine`, call settings, product data | [02-system-architecture.md](../02-system-architecture.md) |
| Rules R-ALG-01, R-ING-01, R-HIST-01, R-ONE-01; ingredient lists | [05-guardrails-and-security.md](../05-guardrails-and-security.md) |
| Failures, limits, fallbacks | [06-reliability-and-scalability.md](../06-reliability-and-scalability.md) |
| Decisions D-04, D-06, D-10, D-15, D-19, D-20, D-21 | [01-decisions.md](../20-skinwise-mvp/3-decisions/01-decisions.md) |

## Phase status

| Phase | State |
|---|---|
| 1 Discover, 2 Design | Done in the shared folder; the search and compose design was reviewed on 2026-12-10 |
| 3 Decide + approve | Supervisor's written "go" received (reported by the owner on 2026-12-13, D-30) |
| 4 Slice + plan | **Drafted 2026-12-09** in [`4-build/`](4-build/README.md): slices 4a to 4e, 5a, 5b. Not approved |
| 5 to 10 | **Built and tested in Docker on 2026-12-20** in one pass with features B to D: see [`5-results/results.md`](5-results/results.md) and the build decisions in [`../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md`](../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md). Not yet reviewed by a person |

## Done when

Journeys J1, J5, J6, J7, J8, J13 pass. A non-Korean brand and a product with unreadable ingredients never appear. The AI hand-check on ten test profiles is saved in `5-results/`.

## Open items for this feature

- Look at the real Skinnora pages: which category pages map to which category, and the list of Korean brands. Not decided until slice 4.
- Claude Console spend limit and API key, put in `.env` by the owner, before slice 4d.
- The cost estimate (about $36) is out of date: a from-scratch search can use 6 AI calls. Redo it.
- Build the ingredient table (about 30 ingredients, each with a source).
- Verify the exact SDK call for structured output with fallback in slice 4.
- If late: the from-scratch routine drops to cleanser, moisturiser and sunscreen. More cuts are suggested in the build plan; the sizes add up to more days than are left (see its schedule warning).
