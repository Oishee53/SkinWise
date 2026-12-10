# Feature A: Safety base

The user can sign up, say they are an adult, describe their skin, answer the safety questions, and get either "go on" or a doctor screen. Nothing else works without this. It includes the Docker start.

Build slices (D-18): **1** Docker walking skeleton; **2** account, age gate, skin profile and climate, safety questions, safety gate, doctor screen. Slice 2 was cut into 2a, 2b and 2c in the [build plan](4-build/README.md).

## What this feature uses

| Topic | Where it is written |
|---|---|
| Flows 1 (age gate) and 2 (safety check) | [01-flows.md](../20-skinwise-mvp/2-design/01-flows.md) |
| Questions and what "skip" does | [03-inputs.md](../20-skinwise-mvp/2-design/03-inputs.md) |
| Rules R-AGE, R-EMG, R-DERM, R-PREG, R-ISO, R-RX, R-PROC, R-COND; the safety gate | [05-guardrails-and-security.md](../05-guardrails-and-security.md) |
| Profile, assessment, session | [03-domain-model.md](../03-domain-model.md) |
| Containers, `make` commands | [02-containers.md](../20-skinwise-mvp/2-design/02-containers.md) |
| Decisions D-05, D-08, D-09, D-11, D-12 | [01-decisions.md](../20-skinwise-mvp/3-decisions/01-decisions.md) |

## Phase status

| Phase | State |
|---|---|
| 1 Discover, 2 Design | Done, in the shared folder `20-skinwise-mvp` |
| 3 Decide + approve | Waiting for the supervisor's written "go" (D-23: one "go" for all four features) |
| 4 Slice + plan | **Drafted 2026-12-09** in [`4-build/`](4-build/README.md): slices 1, 2a, 2b, 2c. Not approved |
| 5 to 10 | Not started. Phase 5 (Dockerize) is slice 1 |

## Done when

Journeys J2, J3, J4 pass in the browser. Every safety rule has a test for each branch. A stop is recorded and blocks search. All tests run in Docker.

## Open items for this feature

- A named reviewer signs the safety rules (question 1). Until then, test data only.
- Sources are in [09-safety-sources.md](../09-safety-sources.md); several rules are only partly supported. Still unread: official DGDA rules.
- Confirm 999 from an official page before it is shown to users.
- Move the repo into WSL before slice 1.
