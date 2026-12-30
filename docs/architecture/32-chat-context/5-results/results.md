# The chat remembers what it showed: results

Built on 2026-12-30 after the owner approved the [plan](../2-design/01-plan.md). Decision D-41.

## The owner's two questions, with the real AI

| | Before | Now |
|---|---|---|
| "does this isntree one have retinol in it?" | Another product (Airy Sun Stick), "we have no information about retinol" | The Watery Sun Gel: "No: retinol is not one of the 33 ingredients on its list" |

A new chat, "Find a sunscreen that goes with my products" and then "does the first one have niacinamide in it?", gave the first card and "Yes".

## What was built

- `services/chat_memory.py`: what the AI may read of the chat. The user's lines about health are left out as a whole, as before. In the agent's own answers only the sentences that sound like it are. An answer that code wrote from a safety answer gives back only the products it showed. Product names come from our own catalogue, not from the page's text.
- `check_product`: a full name wins, then the product the chat showed last. When several still fit, the agent gets the names and asks. It no longer picks by alphabet.
- `check_product` with an ingredient: code reads the whole list and writes the answer. Without a full list, or for a word we do not know, it never says a plain "no". For relatives (retinal when asked for retinol) it names them.
- The page keeps the names of the shown products when it shortens a long answer, and sends eight messages back instead of four.

## Different from the plan

- **Added: a check on what the AI writes about ingredients** (`unchecked_ingredient`). In the first real trial the answer was right by luck: the AI said "does not contain retinol" after seeing at most six ingredients. Code now compares such sentences with the whole list and sends a wrong or unsupported one back. For a product that did not pass, right and wrong get the same reply (D-05).
- The shown products stay at the end of the remembered answer and the text before them is shortened. With the names first, the filter for answers that come from a safety answer would not have recognised them.

## Raw code in an answer

Once in the real trial the AI wrote the arguments of its tool (`json { "product_numbers": ...`) into the text the user reads. Code now takes such data out (`split_code`). When the AI answered without its tool, the product numbers and the topic in that data still count, so an emergency written that way opens the safety question. Data for another tool, or data that was cut off, is not an answer: the AI has to answer again. Tested with a scripted AI, with the text from the trial; the real AI does this too rarely to repeat it on purpose.

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 1,052 passed |
| Backend integration tests | 325 passed |
| Web lint, build, tests (140) and API types | Passed |
| Browser journeys | 31 passed, run again after the last change |

A full memory costs about 440 more input tokens for one AI call (2,349 instead of 1,909). In the first trial three questions within ten seconds reached the free AI's limit per minute; at a normal pace it did not happen.

## Not done, and known limits

- The exam was not run. It now has 32 questions (31 and 32 are this case); the last score, 28 of 30, is from before this change.
- The check on ingredient claims reads English only, and only names that our lists know.
- Leaving the page still starts a new chat.
