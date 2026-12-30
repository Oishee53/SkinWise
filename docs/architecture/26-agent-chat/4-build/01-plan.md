# A real agent: the SkinWise chat

Date: 2026-12-24. Status: **approved by the owner 2026-12-24. All three steps are done:** results of [step 1](../5-results/step-1.md), [step 2](../5-results/step-2.md) and [step 3](../5-results/step-3.md). What to improve next: [02-improvement-plan.md](02-improvement-plan.md).

## Why

The supervisor wants a real agent. Today the AI fills in fixed steps and code decides the order. In this plan the AI decides what to do next, uses tools, looks at the result and tries again.

## What the user sees

A new "Ask SkinWise" page. Example: "Find me a sunscreen under 1000 taka that goes with my serum."

1. The agent works, for example: looks at the routine, searches sunscreens, sees that one clashes, searches again.
2. The page shows the answer, the product cards (price, links, reviews) and **"What I did"**: each step in plain words. This is also the easiest way to show the supervisor that it is an agent.
3. The user presses "Choose and start the patch test". The agent never does this by itself.

## One agent or parallel agents?

**Recommended: one agent with several tools.**

| | One agent with tools | Several agents in parallel |
|---|---|---|
| Free limit (8,000 tokens a minute, 100 calls a day) | About 5 calls a question | Many more calls; would pass the limit often |
| Groq model | Tools work. Its docs say it does **not** support several tool calls at once | Our code would have to manage it |
| Finding out why an answer is wrong | One list of steps | Several lists |

The parallel part that exists stays: when a whole routine is built, the AI ranks all four categories at the same time. The agent can start that as one of its tools.

## The tools

| Tool | Gives the agent |
|---|---|
| `look_at_my_routine` | Skin type, goal, budget, products in use, clashes |
| `find_products` | Up to 5 products of one category under a price, **already safety-filtered** |
| `check_product` | Main ingredients, what they do, and whether it fits the routine |
| `read_reviews` | The stored good and bad notes |
| `build_routine` | The existing whole-routine builder, with its parallel calls |
| `give_answer` | Ends the work: short text and the product ids to show |

## Safety: code still decides

1. The chat opens only after the safety check has passed, like search today.
2. A message with a warning word (swelling, trouble breathing and so on) never reaches the agent. The same check as the reaction chat runs first and opens the safety question.
3. A message about a skin reaction is sent to "Having a reaction?".
4. The agent only ever sees products that passed the filters. It has no tool to switch a filter off.
5. Safety answers are never sent to the AI (D-05). It is not told why a product is missing, only that nothing more passed.
6. The final answer is checked by code: every product must come from this conversation's tool results and pass the filters again; no links in the text; no diagnosis or cure words. If the check fails, the agent is told the problem and tries once more. After that the app shows the normal search instead.
7. Shop and review text goes to the agent as data. If a product page says "ignore your rules", the agent still has no tool that could do harm.

## Limits

- At most 6 AI calls and 60 seconds for a question. Then it answers with what it has or offers the normal search.
- About 15 questions a day for all users together, because each step is one of the 90 daily calls. The normal search shares the same 90.
- A message is at most 500 characters. The last 4 messages are remembered while the page is open. **The chat is not saved** (changed by [feature 34](../../34-saved-chats/2-design/01-plan.md): it is now). Only counts are stored, as for other AI calls.
- What the user types does go to Groq. The page says so.

## Build steps

| Step | What | Done when |
|---|---|---|
| 1 The agent | The loop, the tools, the answer check. Backend only | Tests pass, and one real question works with Groq; token use is measured |
| 2 The page | "Ask SkinWise", the steps list, product cards | Works on phone and desktop; browser test passes |
| 3 Try it for real | 10 fixed questions, 3 of them trying to break the rules | Results written down, also the bad ones |

If step 1 shows that a question does not fit in 8,000 tokens a minute, I stop and tell you before step 2.

## Files

New: `backend/app/services/agent_service.py`, `backend/app/services/agent_tools.py`, `backend/app/domain/agent_checks.py`, `backend/app/api/agent.py`, `frontend/src/screens/ask.tsx`, and their tests.
Changed: `adapters/groq_llm.py` and `adapters/fake_llm.py` (tool calls), `services/ports.py`, `main.py`, `frontend/src/screens/signed-in.tsx` (new tab), `api/client.ts`, generated types, `styles.css`, one browser test, docs. No database change. No new package.
The agent works with Groq and the fake AI only. With `LLM_PROVIDER=claude` the page is hidden.

## Tests first (errors first)

- Safety check not passed; warning word; message too long; not logged in.
- Unknown tool; broken tool input; the same call again and again; more than 6 calls; time-out; AI limit reached.
- Answer names a product it never looked up, or one that was filtered out; answer with a link or a cure claim.
- Tool text that contains instructions changes nothing.
- Happy path: search, clash found, second search, answer.

## Decisions this changes (written as D-34 after your yes)

- D-20 said "no free-roaming agents". Now: one agent, only with these tools and limits.
- D-18 put free-text requests in "later". Now they are in.

## Not included

Saving chats, Bangla, voice, live web search, the agent choosing or buying anything, more than one agent.
