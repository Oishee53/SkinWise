# SkinWise architecture docs

Start here. Files are numbered so you can read them in order: why, what, how, how we test, how we build.

SkinWise is an AI skincare agent for Korean skincare products. It checks safety first, then either fits a replacement into the user's routine or builds a routine from scratch, and follows up. Scope updated 2026-12-08.

## Done

- Phase 0 setup: repo, `CLAUDE.md`, coding standards (`13-coding-standards.md`), this index.
- Features B, C and D built in one pass on 2026-12-20 (slices 3a to 7b): [`22-my-routine/5-results/results.md`](22-my-routine/5-results/results.md), decisions in [`20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md`](20-skinwise-mvp/3-decisions/04-build-decisions-features-b-to-d.md).

- Feature A (slices 1 to 2d): [`21-safety-base/5-results/`](21-safety-base/5-results/).
- Audit of the whole project on 2026-12-23, with fixes and the first full browser run: [`24-after-you-start/5-results/audit-2026-12-23.md`](24-after-you-start/5-results/audit-2026-12-23.md).
- New look (green), both steps built: [`21-safety-base/4-build/06-design-refresh.md`](21-safety-base/4-build/06-design-refresh.md).

- Real Skinnora products, shop links, buyer reviews and a free AI (Groq) on 2026-12-24: [`25-real-products/5-results/results.md`](25-real-products/5-results/results.md).

## Planning (finished phases)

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
  - Split into four features on 2026-12-09 (D-23).

## Features (D-23)

| Feature | Build slices | Folder |
|---|---|---|
| A Safety base | 1, 2 | [`21-safety-base`](21-safety-base/README.md) |
| B My routine | 3 | [`22-my-routine`](22-my-routine/README.md) |
| C Find products | 4, 5 | [`23-find-products`](23-find-products/README.md) |
| D After you start | 6, 7 | [`24-after-you-start`](24-after-you-start/README.md) |
| Real products, links, reviews, free AI | 25 | [`25-real-products`](25-real-products/5-results/results.md) |
| Ingredient knowledge base and agent team | 28 | [`28-knowledge-and-agent-team`](28-knowledge-and-agent-team/5-results/results.md) |
| LangGraph and LangChain | 29 | [`29-langgraph`](29-langgraph/5-results/results.md) |
| Ingredient and general questions | 30 | [`30-ingredient-questions`](30-ingredient-questions/5-results/results.md) |

Build in the order A, B, C, D: each needs the one before. The shared design (flows, containers, inputs, decisions) stays in `20-skinwise-mvp`; the feature folders hold only what is specific to them, and slice docs go in each `4-build/`.

## Next

- A real agent, "Ask SkinWise": [plan](26-agent-chat/4-build/01-plan.md). Built: [step 1, the agent](26-agent-chat/5-results/step-1.md) and [step 2, the page](26-agent-chat/5-results/step-2.md). [Step 3](26-agent-chat/5-results/step-3.md) asked 10 fixed questions: 4 passed at first, 9 after fixes. [Improvement plan](26-agent-chat/4-build/02-improvement-plan.md): [step 1, safety messages](26-agent-chat/5-results/improvement-1-safety.md) and [step 2, better answers](26-agent-chat/5-results/improvement-2-answers.md) are built; [step 3, the exam](26-agent-chat/5-results/improvement-3-exam.md) is built but not fully run; [step 4, ready to show](26-agent-chat/5-results/improvement-4-ready-to-show.md) is done.
- Knowledge base and agent team: [design](28-knowledge-and-agent-team/2-design/01-design.md) and [results](28-knowledge-and-agent-team/5-results/results.md). Built.
- LangGraph and LangChain: [design](29-langgraph/2-design/01-design.md) and [results](29-langgraph/5-results/results.md). Built.
- Live shop check and automatic reload: [plan](31-live-shop-check/2-design/01-plan.md). [Slice 1, the reload](31-live-shop-check/5-results/slice-1-reload.md), and [slice 2, the live check on the Ask page](31-live-shop-check/5-results/slice-2-live-check.md), are built. So is [slice 3, the routine and the normal search](31-live-shop-check/5-results/slice-3-routine-and-search.md).
- The chat remembers what it showed: [plan](32-chat-context/2-design/01-plan.md) and [results](32-chat-context/5-results/results.md). Built.
- The whole shop, and answers that say what passed: [plan](33-whole-shop/2-design/01-plan.md) and [results](33-whole-shop/5-results/results.md). Built.
- Saved chats: [plan](34-saved-chats/2-design/01-plan.md) and [results](34-saved-chats/5-results/results.md). Built.
- What the user names decides (concerns, kind, ingredient): [results](35-named-concerns/5-results/results.md). Built.
- The shorter safety check: [results](36-shorter-safety-check/5-results/results.md). Built.
- Gentle products while taking isotretinoin: [results](37-gentle-on-isotretinoin/5-results/results.md). Built.
- Owner: click through the SkincareBD links once.
- No medical, supervisor or code review will be done (D-32). The safety rules stay on and stay marked as drafts.
- Owner: walk the full loop by hand (D-13).

## Document map

| File | Purpose | Status |
|---|---|---|
| [`01-vision-and-goals.md`](01-vision-and-goals.md) | Why SkinWise exists, who it is for | Draft |
| [`02-system-architecture.md`](02-system-architecture.md) | Components, API, pipeline, AI, product data | Draft |
| [`03-domain-model.md`](03-domain-model.md) | Profile, product, routine, reaction, check-in | Draft |
| [`05-guardrails-and-security.md`](05-guardrails-and-security.md) | Safety rules, AI guardrails, security, privacy | Draft |
| [`06-reliability-and-scalability.md`](06-reliability-and-scalability.md) | Failures, retries, limits | Draft |
| [`07-testing-strategy.md`](07-testing-strategy.md) | Unit, contract, component, browser tests | Draft |
| [`08-implementation-roadmap.md`](08-implementation-roadmap.md) | Slices, order, dependencies, time | Draft |
| [`09-safety-sources.md`](09-safety-sources.md) | Web sources behind each safety rule, and where they disagree | Draft, not clinically reviewed |
| `13-coding-standards.md` | How code is written | Done |
| [`27-demo-script.md`](27-demo-script.md) | How to show the app in 10 minutes | Done |

Each feature gets its own folder `NN-feature-name/` with `1-discovery/`, `2-design/`, `3-decisions/`, `4-build/` and `5-results/`.
