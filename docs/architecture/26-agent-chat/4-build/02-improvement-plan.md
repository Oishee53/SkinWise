# What is left, and what to improve

Date: 2026-12-27. Status: **steps 1 ([results](../5-results/improvement-1-safety.md)) and 2 ([results](../5-results/improvement-2-answers.md)) are built; step 3 is built, but only 8 of its 25 questions were asked so far ([results](../5-results/improvement-3-exam.md)); step 4 is built except the product reload on 30 December ([results](../5-results/improvement-4-ready-to-show.md)).** Deadline: 31 December 2026.

How it was checked: 13 questions to the real AI (27 calls), 59 everyday messages against the word lists, the product database, the code and the version 1 goals. The automatic tests were not run again: the code is the same as commit `6feb637`, which passed.

## Good already

- One agent that picks its own steps, with fixed tools, limits and a check of every answer. This is a real agent.
- Filters are in code. In all runs so far, no filtered product and no medical claim was shown.
- It handled things nobody built on purpose: a cleanser and sunscreen "together under 1500" (885 taka), "what is missing in my routine?" (a morning sunscreen), and a question in Bangla written with English letters.

## Problems found

| # | Problem | Proof | How bad |
|---|---|---|---|
| 1 | **Emergency messages are missed.** The word list opened the safety question for 2 of 21 ways to describe an emergency in English, and 0 of 5 in Bangla | "I can not get air" got: "I can only help with Korean skincare product questions". Four others ("my throat feels tight", "my face is puffing up", two in Bangla) were only called a skin reaction | **Critical** |
| 2 | When the AI is down or the daily limit is reached, only that word list is left, and the reply does not say where to go in an emergency | `UNAVAILABLE_TEXT` in `agent_service.py` | **Critical** |
| 3 | **Product data gets too old on 31 December, about 12:11 Bangladesh time.** After that nothing is suggested | All prices were loaded on 24 December; the limit is 7 days | **High: deadline day** |
| 4 | It says we have no information about products that we do have | "Round Lab Birch Juice sunscreen" and "3W Clinic sunscreen" were not found. The search needs the exact words in the exact order ("... Birch Juice Moisturizing Sun Cream") | High |
| 5 | It cannot say how to use a product or in which order, although the app has rules about time of day and patch tests | "We have no information about that" | Medium |
| 6 | Words that stop harmless questions: "peeling gel", "spreadable", "does this sting?" | Word list check | Medium |
| 7 | The test questions for the agent are not in the project, only in a temporary folder. Nobody can repeat them, and a change can make the agent worse without anybody noticing | No file in `backend/tests` or `scripts` | High for the supervisor |
| 8 | The AI writes a call Groq cannot read about 1 time in 13. The retry works, but can end in "I could not finish my answer" | 2 of 27 calls | Medium |
| 9 | Only 42 of 236 products have buyer reviews (cleansers 4 of 58) | Database | Low |
| 10 | Deleting an account also deletes its count of AI calls | Known | Low |
| 11 | "We have no buyer reviews" can appear twice in one answer, and the page does not say to wait a minute after a whole routine | Seen again today | Low |
| 12 | Old text in the docs: `01-vision-and-goals.md` still says free-text requests are not in version 1 | Read today | Low |

The word-list numbers come from phrases written for this check. They show the gap, they are not a medical list.

## Plan, most important first

| Step | What | Fixes | Done when |
|---|---|---|---|
| **1 Safety** | Better patterns (body part + what happens) in English and Bangla, in both alphabets. A new AI topic "emergency" that opens the safety question. A fixed emergency line in every reply that shows no products | 1, 2, 6 | A test list of emergency phrases all open the safety question, a list of harmless ones does not, also with the AI off |
| **2 Better answers** | Product search that understands different words and order. A new tool "how to use", with fixed text from our own rules. The double sentence and the "wait a minute" note. A card for every product the answer names | 4, 5, 11 | Tests pass and both products from problem 4 are found with the real AI |
| **3 A repeatable exam** | About 25 fixed questions in the project, checked by code, with one command. It prints passed or failed, the number of calls, tokens and seconds | 7 | One command gives a score; the score is in the docs |
| **4 Ready to show** | Reload products on 30 December, fix the call count, update old docs, a one-page demo script, the full loop by hand | 3, 10, 12 | The owner has clicked through the demo once |

If time is short: steps 1 and 4 first. Step 3 is the best one to show a supervisor, because it proves how good the agent is.

Not planned: 8 (the retry handles most cases; the exam will show if it gets worse) and 9 (needs new review sources).

## Found while building step 1, both fixed on 2026-12-27

- The block could stay open after a stop when the computer's clock jumped back.
- More health words before the AI (D-05): "trying to conceive", "diabetes", "blood thinners", and Bangla.

## Not recommended now

| Idea | Why not |
|---|---|
| ~~Several agents~~ | Changed on 2026-12-27 by the owner (D-36): a second free model has its own limit. See [28](../../28-knowledge-and-agent-team/2-design/01-design.md) |
| ~~LangChain or another agent framework~~ | Changed on 2026-12-28 by the owner (D-38). See [29](../../29-langgraph/2-design/01-design.md) |
| Vector database (RAG) | 236 products: a normal search is enough |
| Long memory of the user | More health data to protect; the profile already holds what is needed |
| Training our own model | No data, no time, no need |

## Only the owner can do

- Click a few of the 27 SkincareBD links.
- Walk the full loop once (D-13).
- Know that nobody medical has checked the safety rules (D-32). Step 1 makes the word lists better, not medically approved.
