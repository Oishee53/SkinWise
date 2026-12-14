# Slice 4d: AI shortlist

Needs slice 4c. AI jobs, call settings and guardrails: [02-system-architecture.md](../../02-system-architecture.md) (AI jobs) and [05-guardrails-and-security.md](../../05-guardrails-and-security.md) (AI guardrails). Decisions D-04, D-05, D-20. The AI only orders and explains; code has already decided what is allowed.

## Before it starts (you)

- Set a monthly spend limit in the Claude Console (suggested $50), create an API key and put it in `.env` as `ANTHROPIC_API_KEY`. Never paste it into chat or commit it.

## Step 0: check the SDK call first

At the start of the slice, check against the current Anthropic SDK documentation (the `claude-api` skill) the exact call that combines structured output (`messages.parse`), the refusal fallback, thinking on with low effort, and the timeouts. Write what was confirmed in `5-results/slice-4d.md` before relying on it.

## Behaviour

1. Step 7 of the search: one `shortlist` call for the category. It sends skin details, goals, climate, ingredient names of the products being kept (for the user's own pasted lists, only names found on the safety lists), and the candidates (id, name, price, ingredient names). It sends **no** safety answers, no email, no free text, no typed product names.
2. Candidate text from the shop is passed as data in its own field. The model has no tools.
3. The answer must be a typed object: every candidate id in order, and a reason and caution for the top 3. Code checks that ids were in the input, with no duplicates and no empty answer; a reason is cut to 300 characters and dropped if it contains a link.
4. Results show "AI explanation" on the reason. Patch-test and safety cautions stay code-written text. The pregnancy order (R-PREG-01, R-PREG-04) is applied by code after the AI's order. Up to 3 products are shown.
5. If the call times out (30 s, no retry), is refused, is cut short, or is invalid, or a limit is reached (30 calls per user per hour, 200 per day for the app), that search uses the price order from 4b with a banner: "AI explanation is unavailable".
6. Each call logs the job, model, duration, stop reason and token counts. Never prompts or answers.
7. `LLM_PROVIDER=fake` gives a deterministic fake for tests; `claude` uses the real model (`claude-opus-5-5` in `LLM_MODEL`).

## Files it may touch

```
backend/app/adapters/llm.py               the only place that imports the SDK
backend/app/adapters/fake_llm.py
backend/app/domain/shortlist_check.py     validate the answer against the input (pure)
backend/app/services/shortlist_service.py  ai_limits.py
backend/app/services/search_service.py    plug in step 7
backend/alembic/versions/ (ai_call_log for the limits; no prompts stored)
backend/tests/unit/test_shortlist_check.py
backend/tests/integration/test_llm_adapter.py  test_ai_limits.py  test_search_with_ai.py
frontend/src/components/product-card.tsx  frontend/src/screens/results.tsx
frontend/src/screens/results.test.tsx
e2e/tests/j8-ai-down.spec.ts  j1-replace-cleanser.spec.ts (extended)
docs/architecture/23-find-products/5-results/slice-4d.md  ai-quality.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | Time-out, error, refusal, `max_tokens` cut-off, an invalid object: that category falls back to price order with the banner, and the other steps carry on | integration |
| 2 | An id that was not in the input, a duplicate id, a missing id, an empty list, or the id of a filtered-out product is rejected | unit |
| 3 | A reason with a link is dropped; one over 300 characters is cut | unit |
| 4 | The sent payload has none of: safety answers, pregnancy, medicines, conditions, email, typed names, free text, or any pasted ingredient that is not on a safety list (checked against a profile that has all of them) | unit |
| 5 | A product name that says "ignore your instructions" travels only inside the data field, and anything but a valid id list is rejected | unit |
| 6 | The 31st call in an hour, and the 201st in a day, fall back with the banner and other users are unaffected | integration |
| 7 | No retry is made, the time limit is honoured (fake clock), and a refusal uses the fallback setting | integration |
| 8 | No prompt, answer or health data in the log; token counts are logged | integration |
| 9 | Nothing but `adapters/llm.py` imports the SDK | unit (import check) |
| 10 | The banner and the "AI explanation" label show in the right cases | component |
| 11 | Journeys J8 (AI down: labelled non-AI results) and J1 in full (up to 3 products with reasons that fit the rest) | e2e |

## Done checklist

- [ ] Step 0 confirmed and written down; tests 1 to 11 red first, then green; output in `5-results/slice-4d.md`.
- [ ] **AI quality check by hand:** ten fixed test profiles against the real model; compare with a cheaper model and keep or change `LLM_MODEL` (D-04); a person checks that reasons match the product and make no medical claim; saved as `5-results/ai-quality.md`. This is the only real AI use in this slice.
- [ ] The cost estimate is redone from the measured token counts.
- [ ] `make test` and `make e2e` pass; lint and types clean; the key is in `.env` only.
- [ ] Docs updated; report written.

## Not in this slice

The compose job (slice 5a), an AI guess at what caused a reaction, anything with free text.
