# The whole shop, and answers that say what passed: results

Built on 2026-12-30 after the owner approved the [plan](../2-design/01-plan.md). Decision D-42.

## Products

| Category | Before | Now |
|---|---|---|
| Cleanser | 58 | 88 |
| Sunscreen | 58 | 65 |
| Serum | 62 | 223 |
| Moisturiser | 61 | 188 |
| **Together** | 239 | **564** |

The reload took 11 minutes 45 seconds, one page a second. 27 products have no full ingredient list and are never suggested.

**What it means for the owner.** Cleansers up to 1,500 taka that pass: 9 before, 10 now. Most new ones have fragrance or acids, which the safety answers leave out. All categories, at any price inside the budget: 11 cleansers, 23 sunscreens, 57 moisturisers, 52 serums.

## The answers, with the real AI (a test account with another profile)

| Question | Answer |
|---|---|
| "Find a cleanser under 400 taka" | "There are no cleansers under 400 taka in our list. These are the cheapest that pass." and three cards |
| "okay then under 1500" | Three named, three cards, 24 more |
| "Show me more of these" | Three others, 18 more |

- When nothing passes, code writes the sentence. It says "your checks" and never which one.
- A name that the AI shortened still gets its card, if it fits one product only.
- "Show more (24 more passed your checks)" is a button under the newest answer. The API gives the number (`more`).
- "Shown: ..." is taken out of the text, and the instruction is worded in another way.

## Found on the way

- The first reload lost 19 products: the shop writes "Mary &amp; May", and puts words before the brand ("Remarkable Haruharu WONDER ..."). The reader now finds the brand in the name and drops the words before it. The 19 were loaded by a script afterwards.
- One backend test failed once (`test_a_basic_product_is_checked_on_day_10...`). Docker's clock on this computer jumped back 199 seconds while it was measured; the test needs 7 full days. It passed six times after that, and so did its whole file. No code was changed for it.

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 1,082 passed |
| Backend integration tests | 336 passed (one after a second run, see above) |
| Web lint, build, tests and API types | Passed |
| Browser journeys | 31 passed |

The exam was not run again.

## Known limits

- While the reload runs (about 12 minutes a day), searches use the saved products without the live check.
- "Show more" leaves out what the last four answers showed. After that, a product can come back.
