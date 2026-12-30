# The chat remembers what it showed: plan

Status: approved by the owner on 2026-12-30 and built ([results](../5-results/results.md), with two differences from this plan).

## What went wrong (2026-12-30)

1. "Find a sunscreen that goes with my products" showed three products, first the **Isntree Hyaluronic Acid Watery Sun Gel**.
2. "does this isntree one have retinol in it?" was answered about another product, the **Isntree Airy Sun Stick**, with "we have no information about retinol".

## Causes

| # | Cause | Where | Checked |
|---|---|---|---|
| 1 | An earlier line that sounds like a reaction or health detail is dropped as a whole. This is meant for the user's words, but it also reads the agent's own answers. The first answer said "a buyer reported a reaction to the chemical smell", so all of it was dropped and the AI never saw which products were shown. | `agent_service.py`, `remembered` | Yes: `route(first answer)` gives `reaction`; without that sentence it gives `agent` |
| 2 | When a name fits several products of one kind, code takes the first by alphabet. "Isntree sunscreen" fits three; "Airy" comes before "Watery". It does not look at what was just shown. | `agent_tools.py`, `_check` | Yes, with the saved products. The words the AI really searched with are not logged, so that part is inferred |
| 3 | The list of shown products is put at the end of the remembered answer, which is cut at 600 characters. A long answer loses it. | `ask.tsx`, `saidLine` | Yes: this answer has 709 characters before the list |
| 4 | "Does it have X in it?" cannot be answered. The AI only gets up to 6 ingredients that we can explain, never the full list. This product has 33 ingredients and no retinol, so the right answer was "no". | `agent_tools.py`, `_check` | Yes, with the saved product |
| 5 | Only the last two questions and answers are sent. | `MAX_EARLIER = 4` | Yes |

## The fix

| # | Change |
|---|---|
| 1 | In the agent's **own** answers, leave out only the sentence that sounds like a reaction or health detail, not the whole answer. The user's own lines are dropped as a whole, as today (D-05). |
| 2 | Code finds the products shown before in the earlier answers. When the words fit several products, one that was shown wins, the newest answer first. If none or more than one was shown, the agent gets the names and asks the user which one; code no longer picks by alphabet. |
| 3 | The shown products go first in the remembered answer, so they are never cut off. |
| 4 | `check_product` can be asked about one ingredient. Code reads the product's full list and writes the answer itself: "Yes, its list has …" or "No, … is not in the ingredient list on the shop's page". For retinol it also looks for its close relatives (retinal, retinyl esters). Without a full list it says that we cannot tell. The AI does not see the result for a product that did not pass (D-05). |
| 5 | Remember the last four questions and answers instead of two. |

Not changed: the chat is still not saved, so leaving the page starts a new one. Warning signs, reactions, health details and allergies in a **new** message are handled before the AI, as today.

## Tests, written first

- Error cases: a user line with a health detail is still never sent; an agent answer about a buyer's reaction keeps its other sentences; an unknown ingredient list is never answered with "no"; two shown products of one brand lead to a question, not a guess.
- "This Isntree one" after an answer that showed the Watery Sun Gel gives the Watery Sun Gel.
- Page: the shown products come first and survive a long answer.
- Exam: the two questions above are added as a follow-up pair.
- Then all tests in Docker, and the real chat with the two questions, if the free AI limit allows it.

## Files

`backend/app/services/agent_service.py`, `agent_tools.py`, `agent_graph.py` (one rule in the instructions), `backend/app/domain/ingredient_answer.py`, `backend/app/exam/questions.py`, `frontend/src/screens/ask.tsx`, their tests, and the docs (D-41, results).

## Risk

A longer memory uses more of the free AI's limit per minute. It is measured in the real chat; if it leads to "busy" answers, change 5 goes back to two.
