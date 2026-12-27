# Improvement step 1: safety messages

Date: 2026-12-27. Plan: [02-improvement-plan.md](../4-build/02-improvement-plan.md). Not committed.

## What changed

| Part | Before | Now |
|---|---|---|
| Word list (`warning_words.py`, new) | Fixed English words | Patterns (body part + what happens), in English and in Bangla with both alphabets. Works without AI, also on the "Having a reaction?" page |
| Harmless words | "peeling gel", "spreadable" or "does this sting?" stopped the question | They pass |
| AI topic "emergency" | Did not exist | The message is saved and the yes/no safety question opens, with four emergency signs. No second AI call |
| Emergency line | Only when the page got an error | Under every reply without products, also when the AI is off |

## How good it is

| Check | Result |
|---|---|
| Word list, phrases **never seen before** (two new lists, before their misses were added) | **40 of 70 caught (57%)**, 59 of 59 harmless ones passed |
| Real AI, 14 emergency messages the word list missed, first try | 8 opened the safety question, 6 were sent to the "Having a reaction?" page. None got a shopping answer |
| Real AI, normal questions | None opened the safety question by mistake |

The phrases missed by the word list were then added, so all phrases in the tests pass now. That is not the real score: for new phrases expect about 57%. A word list can never be complete, which is why the AI topic and the emergency line exist. Nobody medical has checked the list (D-32).

## Fixed after the owner's yes (same day)

### The block could stay open after a stop

The clock inside Docker on this computer was seen jumping back by 185 seconds. The app finds the newest safety result by its time, so a stop saved after a jump looked older than the "proceed" before it. This was older than this step.

Fix: a safety result is always saved with a later time than the user's last one (`assessment_repository.py`), whoever saves it: the safety form, a reaction or a check-in.

| Clock | "Trouble breathing" tapped, then a product search: before | Now |
|---|---|---|
| Normal | 403, blocked | 403, blocked |
| 185 seconds back | **201, search allowed** | 403, blocked |

Reaction reports are still listed by clock time, so after a jump a new report can stand lower in the list. That changes no safety decision.

### Health words before the AI (D-05)

More words for pregnancy, illnesses, medicines and treatments, in English and Bangla (both alphabets). Seven messages were tried in the running app: six health messages opened the safety check, one emergency opened the safety question, and no AI call was made.

| Check | Result |
|---|---|
| Phrases never seen before, first new list | 9 of 27 caught |
| Second new list, after adding the misses of the first | 14 of 25 caught |
| Product questions on both lists | 29 of 30 passed |

The misses were added afterwards. **For new phrases expect only about half.** The rest still reach the AI (Groq), so the page keeps asking people to leave health details out, and Zero Data Retention must stay on. An allergy ("I am allergic to fragrance") is not on the list: it belongs in the profile, and the "health" reply points to the safety check.

## Tests (final code, in Docker)

| Part | Result |
|---|---|
| Unit | 696 passed |
| API | 196 passed. Afterwards only three long lines were split, and the unit tests ran again |
| Web | 137 passed (no change in the frontend after that run) |
| Browser | 31 passed |
| Lint, format, types | Clean |

Earlier the same day one API test failed in each of two full runs, a different one each time. The clock is the likely cause. The first (a stop closes the gate) is covered by the fix. The second (`test_an_assessment_12_hours_old_is_refused_and_11_hours_is_allowed`) writes times straight into the database with a margin of one minute, so a jump in the middle of it can still make it fail.

## Still open

- Once, with the real AI, the "no" to a safety question was refused, and the next message worked. It did not come back in about 450 tries with a scripted AI, or in one repeat with the real AI. **Cause unknown.**
- The answer can name three products while fewer cards are shown (once none). Fixed in [step 2](improvement-2-answers.md).
