# Feature D: After you start

The user patch tests a chosen product, starts using it, reports a reaction by typing in a chat, answers check-ins, and gets an alternative if the product does not suit them.

Build slices (D-18): **6** patch test, reaction stop and typed reaction chat; **7** check-in and alternative. Needs feature A, slice 3a of feature B and slices 4a to 4c of feature C (D-25). Cut into five slices in the [build plan](4-build/README.md).

## What this feature uses

| Topic | Where it is written |
|---|---|
| Flows 5 (patch test part), 6 (reaction), 7 (check-in) | [01-flows.md](../20-skinwise-mvp/2-design/01-flows.md) |
| Reaction chat fields | [03-inputs.md](../20-skinwise-mvp/2-design/03-inputs.md) |
| Rules R-PATCH-01, R-ONE-01, R-D1-01, R-HIST-01; the `read_reaction` AI job | [05-guardrails-and-security.md](../05-guardrails-and-security.md), [02-system-architecture.md](../02-system-architecture.md) |
| `RoutineItem` changes, `ReactionReport`, `CheckIn` | [03-domain-model.md](../03-domain-model.md) |
| Decisions D-13, D-14, D-22, D-26, D-27 | [01-decisions.md](../20-skinwise-mvp/3-decisions/01-decisions.md) |

## Phase status

| Phase | State |
|---|---|
| 1 Discover, 2 Design | Done in the shared folder; the typed chat was reviewed on 2026-12-10 |
| 3 Decide + approve | Supervisor's written "go" received (reported by the owner on 2026-12-13, D-30) |
| 4 Slice + plan | **Drafted 2026-12-09** in [`4-build/`](4-build/README.md): slices 6a, 6b, 6c, 7a, 7b. Not approved |
| 5 to 10 | **Built and tested in Docker on 2026-12-20** in one pass with features B to D: see [`5-results/results.md`](5-results/results.md) and the build decisions in [`../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md`](../20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md). Not yet reviewed by a person |

## Done when

Journeys J9, J10, J11 and J16 (full loop) pass. The owner walks one test account through find, patch test and check-in, moving the date forward in the app. The 20 sample reaction messages are checked by hand and saved in `5-results/`.

## Open items for this feature

- The supervisor agrees to testing without real users (question 23, D-13).
- The medical reviewer agrees that the reaction chat does not ask the safety question first (D-22).
- Saving health information without a tick needs a legal check before any real user.
- Check-in dates (question 11) need the supervisor's answer.
- If late: reactions are reported with pick lists instead of typing.
