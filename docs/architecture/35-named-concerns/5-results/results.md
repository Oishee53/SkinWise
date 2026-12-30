# What the user names decides: results

Built on 2026-12-30 after the owner approved the five fixes in the chat. Decision D-44.

## What was wrong

The owner asked: "im a 23 year old straight alpha male. suggest me a skincare product for my dry, acne prone skin". The answers were only moisturisers, then only products with niacinamide, and an anti-melasma cream as the best one.

- The search needed a kind of product, so the AI chose one.
- It took only one concern. Acne counted 1 point, the profile's goals 10 and 2.
- The AI added an ingredient by itself.
- "Show more" lost the concern.
- "Formulated for acne-prone skin" was not on the list of claims that code refuses.

## What works now

| Fix | How |
|---|---|
| 1. Every named concern counts | Code reads them from the user's words (`concerns_in`), also when the AI forgets one. All get weight 10, the profile's goals 2 |
| 2. No kind named: the best of each kind | New category `ANY`: cleanser, serum and moisturiser that go together. If the AI shows fewer, code adds the others |
| 3. An ingredient only when asked for | Code compares it with the user's words, also misspelled or by another name (vitamin C, ascorbic acid) |
| 4. The concerns stay | They are read from the saved chat and count until the user names others |
| 5. Claims | "Formulated, designed, made, specially for", "gently" and "stripping" are sent back, unless the shop data or a review says it |

A kind or an ingredient that the user did not name is sent back to the AI once. If it insists, it gets its way: the user may have used words that code does not know, for example Bangla.

Without the AI, code can now also answer "something for my dry, acne prone skin".

## Safety

No filter was changed. Every product still passes all fixed rules, and the products of the three kinds are checked against each other. A question with health words is not read for concerns.

## Tried with the real AI

The owner's three questions, with a test account that has the same skin details (deleted afterwards):

| Question | Answer |
|---|---|
| The question above | Cleanser (SKIN1004), serum (Cos De Baha) and moisturiser (Haruharu Wonder), ordered for breakouts and dryness |
| "Show me more of these" | The next cleanser, serum and moisturiser, the same concerns |
| "what's the BEST product for me then" | One of the first three |

In an earlier run the AI showed only one of the three kinds. That is why code now adds the others.

## Tests (in Docker)

| Check | Result |
|---|---|
| New tests on the old code | 12 of the first 25 failed, as they should |
| Lint, format, types | Passed |
| Backend unit tests | 1,109 passed |
| Backend integration tests | 381 passed |
| Browser journeys | 32 passed |

Five old tests were changed: their scripted AI chose a kind or an ingredient that the question did not name.

Not run: the web unit tests (no web file was changed) and the exam (32 questions, needs a higher daily AI limit).

## Known limits

- Many answers still have niacinamide. The knowledge base lists it for breakouts and for dryness, so it scores well for both. That is the ranking, not a filter.
- For three kinds at once the two helper agents are not asked: that would be six AI calls for one question. The knowledge base and the fixed rules order the products.
- Which of the three is "the best one" is the AI's choice and can differ between two tries.
- Code reads concerns in English only. In other languages the AI names them.
