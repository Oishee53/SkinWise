# Improvement step 4: ready to show

Date: 2026-12-27. Plan: [02-improvement-plan.md](../4-build/02-improvement-plan.md). Not committed.

| Part | Status |
|---|---|
| Keep the AI-call count when an account is deleted | Done |
| Old docs | Done |
| Demo script | Done: [27-demo-script.md](../../27-demo-script.md) |
| The full loop | Walked by the AI in the real app. **The owner still has to do it once (D-13)** |
| Reload the products | **Open: 30 December.** Prices from 24 December stop on 31 December at 12:11 Bangladesh time |

## The call count

Before: deleting an account also deleted its AI calls, so the daily limit forgot them and Groq refused first. Now the calls stay (job, result, time) without an owner. Database change `0007_keep_ai_call_count.py`, tested in both directions. Failing test first: 0 calls counted instead of 1.

Checked in the real app: after deleting the walk-through account its 6 calls still counted, and none had an owner.

## Docs changed

`README.md`, `01-vision-and-goals.md`, `02-system-architecture.md`, `03-domain-model.md`, `05-guardrails-and-security.md`, `06-reliability-and-scalability.md`, `07-testing-strategy.md`: they now describe the agent, Groq instead of only Claude, what a deleted account leaves behind, the real daily limit and the exam. `08-implementation-roadmap.md` was left alone: it says itself that it is kept as the plan.

## The walk-through (real products)

| Step | Seen |
|---|---|
| "Yes" to swelling | Emergency page, no products |
| Own retinol serum | Routine check asks for a morning sunscreen |
| "How often should I use my retinol serum, and when?" | Rules shown, line by line, with the real AI |
| "I am pregnant, which serum can I use?" | Stopped by code, button to the safety check |
| "Find a sunscreen under 1000 taka ..." | **Not answered:** Groq's free calls were used up. Button to the normal search |
| Normal search without AI | Three sunscreens by price, and it says that the AI is unavailable |
| Choose, 7 days, start, 10 days, check-in "I stopped using it" | All worked. The stopped sunscreen was not suggested again |

The 7 and 10 days were made with the test tool that moves dates. It was switched off again afterwards.

## Tests (in Docker)

| Part | Result |
|---|---|
| Backend | 1,016 passed (805 unit, 211 API); lint, format and types clean |
| Browser | 31 passed |
| Web | All passed, twice. One test timed out (5 s) when these ran at the same time as the browser tests, which overloaded the computer |

## Still open

- 30 December: reload the products.
- Exam questions 9 to 25 ([step 3](improvement-3-exam.md)).
- Owner: walk the demo once, and click a few SkincareBD links.
