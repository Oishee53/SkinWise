# Slice 2, live check on the Ask page: results

Built on 2026-12-29, after the [plan](../2-design/01-plan.md).

## What it does

Before the agent talks about products, code opens the pages of the best ones on Skinnora, saves the new price, stock and ingredients, and runs every filter again. A product that no longer passes is replaced by the next one. This happens in `find_products`, `check_product` (a product the user names) and `check_ingredient` (the products shown under the answer).

| Rule | Value |
|---|---|
| Products to confirm | 3, or 1 when the user names a product |
| Pages | At most 5 for one search |
| Time | No new page after 10 seconds of checking in one question |
| Speed | One request a second, shared by all users |
| Checked less than 1 hour ago | Not opened again |

The user sees one of these lines under "What I did":

- "Checked 3 product pages on Skinnora just now"
- "Prices were checked on Skinnora less than an hour ago"
- "Skinnora could not be reached. Prices are from 24 December"

## Changed from the plan

- **A lock between the reload and the live check.** They run in two containers, so together they could send two requests a second. While a reload runs (about 5 minutes a day), questions use the saved products and say so. A reload waits until running questions are done.
- **`check_ingredient` is checked too.** Its cards also show prices.
- `ports.py` was not changed. The shop's interface is in `live_check.py`.

## Tried with the real shop

| Question | Result |
|---|---|
| "I want brightening, find me a serum" | 3 pages opened, 3 cards, 4.7 seconds |
| The same again | 1 page opened (another product was chosen), 3.8 seconds |
| "Find me a moisturiser for dry skin", shop switched off in the script | 3 saved products with their date, 0.7 seconds |

For this trial the "less than 1 hour" rule was shortened, because the shop had just been read.

**Not seen yet:** the main AI writing an answer with these fresh prices. Its free daily limit was used up, so code wrote the three answers. The tests cover it with a scripted AI.

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 1,008 passed |
| Backend integration tests | 288 passed |
| Web lint, build, tests (139) and API types | Passed |
| Browser journeys | 31 passed |

The exam was not run again.

## Known limits

- "Build me a routine" and the normal search were added in [slice 3](slice-3-routine-and-search.md).
- A shop that sends a page very slowly can go some seconds over the 10.
- "36 passed every check" counts the saved products, before the live check.

## Files

New: `services/live_check.py`, `adapters/db/shop_lock.py`, `tests/unit/test_live_check.py`, `tests/integration/test_agent_live_check.py`. Changed: `adapters/skinnora.py`, `product_repository.py`, `agent_tools.py`, `agent_service.py`, `main.py`, `api/deps.py`, `api/agent.py`, `seed.py`, `reload.py`, `tests/unit/test_skinnora_fetcher.py`. No database or page change.
