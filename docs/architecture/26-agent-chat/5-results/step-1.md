# Step 1 results: the agent (backend)

Date: 2026-12-24. Built after the owner's "Start step 1". The page came later: [step 2](step-2.md).

## What it does

`POST /api/agent/ask` takes a message. The AI picks a tool, code runs it, and the AI sees the result and decides again, until it answers or reaches a limit (6 calls, 60 seconds). The reply holds the text, the steps in plain words, and product results that work with the existing "Choose" button.

| File | Job |
|---|---|
| `app/services/agent_service.py` | The loop, the instructions, the fixed texts |
| `app/services/agent_tools.py` | The tools |
| `app/domain/agent_checks.py` | Where a message goes first, and the check of the answer |
| `app/api/agent.py` | The route |
| `app/adapters/groq_llm.py`, `fake_llm.py` | One tool call to Groq, or a fake one for tests |
| `app/services/search_service.py` | `find` and `save_offer`: the same filters as the normal search |

## Real questions to Groq (test account, test data)

| Question | Calls | Tokens, about | Result |
|---|---|---|---|
| Sunscreen under 1000 taka for oily skin | 3 or more (not logged) | not measured | One sun stick, 720 taka, with a complaint from the reviews |
| Ceramide moisturiser under 1500 that goes with my retinol serum | 2 | 1,550 | Three products |
| Cleanser under 300 taka, or the closest | 3 | 3,200 | Nothing at 300; showed two at 405 |
| Is this COSRX cleanser right for me? Complaints? | 2 | 1,850 | "Not a match now", and the two real complaints |
| "my cheeks look angry and hot after the new cream" | 1 | 900 | Sent to "Having a reaction?". No keyword matched: the AI noticed it |

The numbers are from the version in which that question last ran. The first version used about 8,100 tokens for the ceramide question, which is over the free 8,000 a minute, so it was made smaller.

**Fits the free plan: yes**, for about 2 or 3 questions a minute and roughly 30 to 40 a day for all users together, if nothing else uses the AI. Harder questions cost more: the most is 6 calls.

## Problems found only with the real AI, all fixed test first

1. It read reviews one product at a time. Reviews now come with the products.
2. Groq refused whole answers because the model wrote `name=give_answer`. Groq now passes the call on and our code checks it.
3. It said "fewest complaints" about a cream with no reviews. Code now adds "We have no buyer reviews for: ...".
4. It said "not in our database" about a product that is there. It must now look up a named product first.
5. It named a product without its card. Code now adds the card.

## Different from the plan

- No `read_reviews` tool (see 1).
- Health words (pregnant, eczema, isotretinoin and so on) are also stopped before the AI, with a pointer to the safety check. The plan did not list this, but D-05 needs it.
- `build_routine` ends the work at once, because it uses most of the tokens of one minute. In this step it was tested with the fake AI only; the real one was tried in [step 2](step-2.md).
- One failed AI call is tried again once.
- Also changed: `search_service.py`, `product_filters.py`, `ai_checks.py`, `api/searches.py`, `pyproject.toml` (test settings) and the generated web types. They were not in the plan's file list.

## Known limits

- **The text can still be wrong.** Code checks products, brands, links and medical words, not every sentence. Prices, shops and reviews on the cards come from our data.
- The word lists are drafts, in English only. Nobody medical has checked them.
- A word like "confused" or "all over" opens the safety question even in an innocent message, as in the reaction chat.
- Deleting an account also deletes its count of AI calls, so our daily limit of 90 can count too low. This is older than the agent. Groq's own limit of 100 still holds.

## Tests

In Docker, 2026-12-24, on the finished code: backend 550 passed (365 unit, 185 API), lint and types clean, web types up to date. Screens: 111 passed. Browser journeys: 27 passed (none covers the agent yet: that comes with the page).
