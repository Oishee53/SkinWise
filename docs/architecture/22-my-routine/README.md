# Feature B: My routine

The user enters the products they use now (picked from the catalogue, pasted ingredient list, or name only) and sees a check: clashes, balance, missing sunscreen, and what could not be checked.

Build slice (D-18): **3** current routine entry and routine check. Needs feature A. Cut into 3a and 3b in the [build plan](4-build/README.md); all routine rules are in 3a (D-27).

## What this feature uses

| Topic | Where it is written |
|---|---|
| Flow 3 (routine entry) | [01-flows.md](../20-skinwise-mvp/2-design/01-flows.md) |
| Routine fields | [03-inputs.md](../20-skinwise-mvp/2-design/03-inputs.md) |
| Routine rules R-CLASH-01 to 03, R-LOAD-01, R-BAL-01, R-SUN-01, R-UNK-01; ingredient safety lists; "readable list" | [05-guardrails-and-security.md](../05-guardrails-and-security.md) |
| `RoutineItem`, categories, times of day | [03-domain-model.md](../03-domain-model.md) |
| API: `/api/routine`, `/api/routine/own-products`, `/api/routine/check`, `/api/products?name=` | [02-system-architecture.md](../02-system-architecture.md) |

## Phase status

| Phase | State |
|---|---|
| 1 Discover, 2 Design | Done in the shared folder; the routine design was reviewed on 2026-12-10 |
| 3 Decide + approve | Supervisor's written "go" received (reported by the owner on 2026-12-13, D-30) |
| 4 Slice + plan | **Drafted 2026-12-09** in [`4-build/`](4-build/README.md): slices 3a and 3b. Not approved |
| 5 to 10 | **Built and tested in Docker on 2026-12-20** in one pass with features B to D: see [`5-results/results.md`](5-results/results.md) and the build decisions in [`../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md`](../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md). Not yet reviewed by a person |

## Done when

Journeys J12, J14 and J15 pass (retinoid plus acid; retinoid without sunscreen; pregnant with a retinol serum). Every routine rule has a blocking test and an allowed test. An unknown product is reported as "check incomplete".

## Open items for this feature

- Some routine rules are only partly sourced (R-CLASH-02, R-CLASH-03, R-LOAD-01, R-BAL-01; see [09-safety-sources.md](../09-safety-sources.md)). Review before real users.
- Vitamin C with a retinoid is usually a timing matter, not a ban (R-CLASH-02); the reviewer should confirm.
- The reviewer approves the wording of the "ask your doctor or pharmacist" warning (D-24, question 10).
- Finding a product by name comes in 3b, after slice 4a has filled the catalogue.
