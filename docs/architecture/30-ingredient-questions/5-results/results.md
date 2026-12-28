# Ingredient questions and false "reaction" answers: results

Built on 2026-12-28, after the [design](../2-design/01-design.md).

## Before and after (real AI)

| Message | Before | Now |
|---|---|---|
| is retinol suitable for me? | "This sounds like a skin reaction" | An answer from our checks, 0.4 s |
| i dont have any reaction.. can i start retinol with what you suggested? | "This sounds like a skin reaction" | An answer from our checks, 0.4 s |
| is retinol suitable for me? (pregnant test user) | - | No, why, ask a doctor, niacinamide as another option |
| Can I use vitamin C and retinol together? | - | Vitamin C in the morning, retinol in the evening |
| Should I wash my face with hot or cold water? | - | A general answer, marked as not from our sources |

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 984 passed |
| Backend integration tests | 261 passed |
| Web lint, build, tests and API types | Passed (139 tests). One part failed once while browser tests, a build and the exam ran at the same time; it passed alone |
| Browser journeys | 31 passed |

## The exam (now 30 questions)

Questions 7 to 30 were asked: 20 of 24 passed. After two fixes, 18, 19, 26 and 28 to 30 were asked again: 6 of 6. Together with 1 to 6 from 27 December, the newest answer to each question passes for **27 of 30**. These are several runs, not one.

Questions 9, 14 and 21 failed then. They were fixed the same day, see the next part.

The two fixes: "How often should I use my retinol serum?" went to the new tool instead of the usage rules, and the vitamin C with retinol answer left out the times of day.

## Second round: the last three questions and the small tips

| Question | Cause | Fix |
|---|---|---|
| 9 Is there a cheaper one? | The AI chose the price limit, named it, and once showed the cheapest product again as "cheaper" | `find_products` has `cheaper`: code reads the products of the last answer and only gives cheaper ones, or says there are none. An answer with a price that no tool and not the user gave is sent back |
| 14 Round Lab or 3W Clinic sunscreen? | "3W Clinic" fits 8 products and the first one was taken | Words that fit several kinds give the AI a list to choose from. Exact words count more than a likely typo |
| 21 A cleanser and a sunscreen, together under 1500 taka | The AI called `how_to_use` although nobody asked, and that ended the work with one product | With two kinds found, `how_to_use` is questioned once. An unfinished answer now shows the best of each kind |
| Small tips in product answers | The check did not know "add", "layer" and "try" | It does now: such an answer is sent back |

Also: stray "product_numbers: [1, 2, 3]" and a star before "3W Clinic" are taken out of the text.

Asked again with the real AI: 8, 9, 14, 18, 20 and 21 all passed. Now the newest answer to **each of the 30 questions passes**. This is not one full run: the answers come from several runs on 27 and 28 December, most of them before the last changes. In the last run the main AI reached its daily limit, so the smaller AI finished 9 and answered 18 and 20.

No exam rule changed. The exam and the app now read prices with the same function.

## Known limits

- **A general answer can be wrong.** Once the AI said that cold water closes pores, which is a myth. Code checks brands, medical claims, instructions and "it suits you", not whether the rest is true.
- The question "Did a product cause a problem on your skin?" was not seen with the real AI. It is tested with a scripted one.
- The tip check is a word list for English. A tip in other words, or in Bangla, can still get through.
- "Cheaper" needs the earlier answer in the chat. If the earlier product cannot be recognised, the AI chooses the limit.
- Without a morning sunscreen in the routine, no retinoid or acid product is shown. The answer now says so.

## Files

- New: `domain/ingredient_answer.py`, `tests/unit/test_ingredient_answer.py`.
- Changed: `agent_checks.py`, `concern_fit.py`, `current_product_warnings.py`, `agent_graph.py`, `agent_service.py`, `agent_tools.py`, `ports.py`, `search_repository.py`, `exam/questions.py` and tests. No database change and no change to the page.
