# Ingredient questions and false "reaction" answers: design

Asked by the owner on 2026-12-28, after "is retinol suitable for me?" was answered with "This sounds like a skin reaction". Plan approved the same day.

## Why it happened

| Message | Cause |
|---|---|
| "is retinol suitable for me?" | Our word list let it through. The AI chose the topic "reaction" and nothing checked that choice |
| "i dont have any reaction.. can i start retinol with what you suggested?" | The word list saw "reaction" and did not understand "don't have any" |

The agent also had no tool for a question about an ingredient.

## The owner's choices

| Question | Choice |
|---|---|
| General question that is not in our knowledge base | The AI answers, marked "General information, not from our checked sources" |
| Ingredient fits | Answer and up to 3 products that passed |
| Ingredient does not fit | No, why, and another option for the same goal |
| The AI thinks "reaction" but no word says so | Ask a short question |

## What changes

1. **Word list** (`agent_checks.py`): "I don't have any reaction" and "can retinol cause a rash?" are not a reaction. Any other reaction word in the message still counts. "No reaction until today" and "never had a reaction like this" stay a reaction. Warning signs are checked first and do not change.
2. **Double check** (`agent_graph.py`): topic "reaction" or "health" from the AI is asked once more. The second time, "reaction" shows a question and the button to the reaction page. If the AI cannot be reached for the second look, the question is shown too. "Emergency" is never asked twice.
3. **Tool `check_ingredient`** (`ingredient_answer.py`): code writes the whole answer from the knowledge base, the safety check, the avoid list and the routine rules. It can compare with a second ingredient and with the products suggested last. The AI gets no result, because the text can follow from a safety answer (D-05). The text is not sent back to the AI with the next question.
4. **Topic `general`**: checked by code. No brand, no medical claim, no instructions, no "it suits you", no product cards. The note is added by code.

## Risks

| Risk | What is done |
|---|---|
| A real reaction is missed because of "no reaction" | Only the denied words are taken out; the AI still reads the message, and an unclear one gets the question |
| "It can fit you" sounds like a doctor | It says what was checked, and that fixed rules and not a doctor wrote it |
| A general answer is wrong | It is marked, and it may not talk about brands, treatment or suitability |
