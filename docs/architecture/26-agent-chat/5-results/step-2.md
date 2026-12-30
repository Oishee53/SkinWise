# Step 2 results: the "Ask SkinWise" page

Date: 2026-12-24. Built after the owner's "Start step 2".

## What the user sees

A new tab, **Ask**. The user types a question or taps one of three examples. The page shows the answer, **"What I did"** (each step of the agent), and the same product cards as the normal search, with "Choose and start the patch test". The question box stays in reach at the bottom, on phone and desktop.

| Reply | What the page does |
|---|---|
| Warning sign | Opens the safety question by itself. If that cannot load, it opens the warning-sign list |
| Skin reaction | Button to "Having a reaction?" |
| Health details | Button to the safety check |
| AI cannot answer | Button to the normal product search |
| Safety check, profile or question missing | The reason and a button to it |
| No connection | The error, where to go in an emergency, and the question stays in the box |

## Files

| File | Change |
|---|---|
| `frontend/src/screens/ask.tsx` | New: the page |
| `frontend/src/components/search-results.tsx`, `problem.tsx` | New files, mostly moved out of `results.tsx`, so both pages use the same cards, buttons and error texts |
| `frontend/src/screens/results.tsx` | Shorter; does the same as before |
| `frontend/src/screens/signed-in.tsx`, `api/client.ts`, `styles.css` | The tab, the call, the look |
| `backend/app/api/health.py` | New field `agent`: true if this AI can work with tools. With Claude the tab is hidden |
| `frontend/src/api/schema.d.ts` | Generated again |
| Tests | `ask.test.tsx` (20, new), 4 new in `e2e/tests/journeys-b-to-d.spec.ts`, `layout.spec.ts` (four tabs), `test_health.py` |

Not in the plan's file list: `health.py`, `results.tsx`, the two components, `layout.spec.ts`.

## Choices

- **Leaving the page forgets the chat.** So an old product is never still on offer after something changed.
- The last 4 messages (8 since [feature 32](../../32-chat-context/5-results/results.md)) go back to the AI, with the names and prices of the products shown.
- The page says that the text goes to Groq, that a warning-sign message is kept as a reaction report, and that answers can be wrong.

## Tried with the real AI (test accounts, deleted afterwards)

| Question | Time, about | Result |
|---|---|---|
| Find a cleanser under 1000 taka | 2 s | Three real products, 405 to 880 taka |
| Build a whole routine for me | 3 s | Four products. First time this ran from the chat with the real AI |
| "Show me a cheaper sunscreen than that one", straight after | 1 s | **Not finished**: "I could not finish my answer", with three products. Groq refused (429, limit per minute) |
| The same, 65 seconds later, after fix 1 below | 1.5 s | Knew that "that one" cost 850 taka; three cheaper ones. "Choose" started the patch test |

## Found and fixed

1. After a whole routine the page sent back only "Here is a whole routine", so the AI could not know what "that one" was. Product names now go back too.
2. The page said "the chat is not saved", but a warning-sign message is saved as a report. The text now says so.

## Known limits

- **After building a whole routine, wait about a minute.** It uses most of the free limit per minute. The page does not tell the user to wait.
- When no product has reviews, the answer can say so twice: once by the AI and once by our code.
- In a whole routine every card starts with "1.", because each is the first of its own type. This is older than the agent.
- The limits of [step 1](step-1.md) still hold: a sentence of the AI can be wrong.

## Tests

In Docker, 2026-12-24, on the finished code: backend 551 passed (365 unit, 186 API), web 131 passed, browser 31 passed (4 for the agent, at 320, 375 and 1280 px wide), lint and types clean.

One web run failed (both halves) while the browser tests and a build ran at the same time. The names of the failed tests were not kept. Alone, the same code passed, and so did the later runs, so the likely cause is a busy computer. Do not run them all at once.
