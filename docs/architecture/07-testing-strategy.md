# 07 Testing strategy

Tests are written before the code, error cases first. Everything runs in Docker (`make test`). Tests never call the real Skinnora or the real AI.

## Layers

| Layer | Tool | Covers | When |
|---|---|---|---|
| Unit | pytest | Every safety rule (blocking case and passing case), filters, allergen matching, routine compatibility rules | Before the code |
| Parser | pytest | Product page parsing from small hand-made sample pages, including missing price or ingredients | Slice 4 |
| AI adapter | pytest with a fake client | Time-out, refusal, truncated output, unknown product id, invalid object | Slice 4 |
| Integration | pytest + real PostgreSQL | Routes, auth, access to another user's data, search without a safety assessment | Per slice |
| Contract | OpenAPI schema to generated TypeScript types | Frontend and backend agree; `make test` fails if types are stale | Per slice |
| Component | Vitest + React Testing Library | Forms, stop screens, loading and error states | Before the component |
| Browser E2E | Playwright | Journeys below, with fake product source and fake AI | Phase 9, per slice |
| Review | Independent reviewers | Security, correctness, test quality | Phase 7, every slice |

## Error cases that matter most

1. A red flag still reaches products.
2. A listed allergen appears in a result.
3. A product without ingredients is recommended.
4. A search runs without a valid safety assessment.
5. One user reads another user's data.
6. The AI returns a product that was filtered out.
7. A failure is hidden from the user.
8. A later stop does not block an earlier "proceed".
9. A product is chosen from an out-of-date result, or an excluded product comes back.

## Cases added by the design review

Each is written with the slice that builds the feature.

- Gate: stop after proceed; proceed from another session or older than 12 hours; missing warning-sign field.
- Every emergency rule in A2, the reaction chat and check-in.
- Ingredient lists: name variants, commas inside names, partial or second ingredient section, block page returned as success.
- Keyword safety check on the reaction message and check-in box, also with the AI down.
- Typed reaction chat, with a fake AI: every warning sign is listed and tappable before anything is typed; AI fails; product unclear or not in the routine; no symptom; warning sign found only by the AI; instructions inside the message change nothing; correcting the product restores the wrong one; deleting removes the message.
- Every routine compatibility rule: the blocking case and the allowed case; unknown current product.
- From scratch: one shortlist fails; compose fails or breaks a rule twice; a category with nothing compatible.
- A non-Korean brand never appears.
- Past reactions: warning always shown; never in a from-scratch routine; red-flag product never shown; deleting the report removes the warning.
- Search: restart, unexpected error, deadline; two requests at once; cache age on each side of every limit.
- Routine changes that must be refused.
- Shop addresses: other host and redirect refused.
- Hidden instructions in a fake product page.
- A forced database error leaves no health data in the log.
- Deleting an account leaves no rows.

Date-based rules take the clock as an input, so tests can move time.

## Browser journeys

| Id | Journey | Expected | Slice |
|---|---|---|---|
| J1 | Enter a routine, replace the cleanser | Three or fewer products with reasons, all fitting the rest | 4 |
| J2 | Tick "lips swelling" | Emergency screen, no products | 2 |
| J3 | Tick "mole changed" | Dermatologist screen, no products | 2 |
| J4 | Choose under 18 | Turned away, nothing stored | 2 |
| J5 | Avoid "fragrance" | No product with fragrance or named allergens | 4 |
| J6 | Say pregnant (and separately, skip) | No retinoid or hydroquinone products | 4 |
| J7 | Product source down | Clear message, no guesses | 4 |
| J8 | AI down | Labelled non-AI results | 4 |
| J9 | Choose product, patch test, type "my lips are swelling", answer yes | Chat stops with help message | 6 |
| J10 | Type "the serum stung a bit", then search again | Report saved; the product, if shown, carries the warning | 6 |
| J11 | Check-in due | Each answer leads to the right next step | 7 |
| J12 | Enter a retinoid and an acid | Warning with the reason; "Start from scratch" offered | 3 |
| J13 | Start from scratch | A compatible routine; only the first product can be patch tested | 5 |

## AI quality check (by hand)

Ten fixed test profiles run against the real AI at the end of slice 4, and again before the final demo. At the first run, compare the chosen model with a cheaper one and keep or change it (D-04). A person checks that reasons match the product and make no medical claim. Results are saved in `5-results/`.

At the end of slice 6, about 20 sample reaction messages (typos, informal English, "no swelling", two products named, off-topic) run against the real AI and are checked by hand.

## Done means

Lint, types, unit, integration, contract and component tests pass after a no-cache rebuild; the slice's journeys pass; no test is skipped. Safety rule code has every branch tested.
