# SkinWise architecture docs

Start here. Files are numbered so you can read them in order: why, what, how, how we test, how we build.

SkinWise is an AI skincare agent. It checks safety first, then searches and checks products, then helps the user build or review a routine and follow up on reactions.

## Done

- Phase 0 setup: repo, `CLAUDE.md`, coding standards (`13-coding-standards.md`), this index.

## Planning

- Phase 1 Discover (in progress), in `20-skinwise-mvp/1-discovery/`:
  - Step 1 problem statement: done (`01-problem.md`).
  - Step 2 flow trace: done (`02-flow-trace.md`).
  - Step 3 research: first pass done (`research/`).
  - Step 4 grilling: not started.
  - Step 5 open questions: not started.
- Flowchart lanes to turn into docs:
  - Lane A: start and safety (A1 to A6): profile, safety questions, safety gate, see a dermatologist, age rules.
  - Lane B/C: AI works, then results (B1, C1 to C6): AI search and checks, find or replace one product, build a routine, patch test, review my routine, ingredients explained, routine check.
  - Lane D: after you start (D1 to D3): reaction chat, what we found.
  - Lane E: follow-up check-in.

## Next

- Grilling session (Phase 1, step 4).
- Open questions list for the owner (Phase 1, step 5).

## Document map

| File | Purpose | Status |
|---|---|---|
| `01-vision-and-goals.md` | Why SkinWise exists, who it is for | To write (Phase 1 to 2) |
| `02-system-architecture.md` | Components, flows, containers | To write (Phase 2) |
| `03-domain-model.md` | Profile, product, routine, reaction, check-in | To write (Phase 2) |
| `05-guardrails-and-security.md` | Safety rules, red flags, age rules, privacy | To write (Phase 2) |
| `06-reliability-and-scalability.md` | Failures, retries, limits | To write (Phase 2) |
| `07-testing-strategy.md` | Unit, contract, component, browser tests | To write (Phase 2) |
| `08-implementation-roadmap.md` | Slices and order | To write (Phase 4) |
| `13-coding-standards.md` | How code is written | Done |

Each feature gets its own folder `NN-feature-name/` with `1-discovery/`, `2-design/`, `3-decisions/`, `4-build/` and `5-results/`.
