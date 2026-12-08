# SkinWise architecture docs

Start here. Files are numbered so you can read them in order: why, what, how, how we test, how we build.

SkinWise is an AI skincare agent for Korean skincare products. It checks safety first, then either fits a replacement into the user's routine or builds a routine from scratch, and follows up. Scope updated 2026-12-08.

## Done

- Phase 0 setup: repo, `CLAUDE.md`, coding standards (`13-coding-standards.md`), this index.

## Planning

- Phase 2 Design (done, decisions accepted by the owner 2026-12-07):
  - Flows: `20-skinwise-mvp/2-design/01-flows.md`
  - Containers: `20-skinwise-mvp/2-design/02-containers.md`
  - Decisions: `20-skinwise-mvp/3-decisions/01-decisions.md`
- Phase 1 Discover (done), in `20-skinwise-mvp/1-discovery/`:
  - Step 1 problem statement: done (`01-problem.md`).
  - Step 2 flow trace: done (`02-flow-trace.md`).
  - Step 3 research: first pass done (`research/`).
  - Step 4 grilling: done (`03-grilling-notes.md`).
  - Step 5 open questions: written (`04-open-questions.md`), to be sent to the supervisor.
- Flowchart lanes to turn into docs:
  - Lane A: start and safety (A1 to A6): profile, safety questions, safety gate, see a dermatologist, age rules.
  - Lane B/C: AI works, then results (B1, C1 to C6): AI search and checks, find or replace one product, build a routine, patch test, review my routine, ingredients explained, routine check.
  - Lane D: after you start (D1 to D3): reaction chat, what we found.
  - Lane E: follow-up check-in.

- Phase 3 Decide (in progress):
  - Design review done 2026-12-07: `20-skinwise-mvp/3-decisions/02-design-review.md`
  - Inputs and questions: `20-skinwise-mvp/2-design/03-inputs.md`

  - Scope change 2026-12-08 recorded (D-17 to D-22); not yet reviewed.

## Next

- Design review of the new scope.
- Supervisor answers the open questions (by 12 December).
- The supervisor's written "go".

## Document map

| File | Purpose | Status |
|---|---|---|
| [`01-vision-and-goals.md`](01-vision-and-goals.md) | Why SkinWise exists, who it is for | Draft |
| [`02-system-architecture.md`](02-system-architecture.md) | Components, API, pipeline, AI, product data | Draft |
| [`03-domain-model.md`](03-domain-model.md) | Profile, product, routine, reaction, check-in | Draft |
| [`05-guardrails-and-security.md`](05-guardrails-and-security.md) | Safety rules, AI guardrails, security, privacy | Draft |
| [`06-reliability-and-scalability.md`](06-reliability-and-scalability.md) | Failures, retries, limits | Draft |
| [`07-testing-strategy.md`](07-testing-strategy.md) | Unit, contract, component, browser tests | Draft |
| `08-implementation-roadmap.md` | Slices and order | To write (Phase 4) |
| `13-coding-standards.md` | How code is written | Done |

Each feature gets its own folder `NN-feature-name/` with `1-discovery/`, `2-design/`, `3-decisions/`, `4-build/` and `5-results/`.
