# Live shop check and automatic reload: plan

Status: approved by the owner on 2026-12-29. Slice 1 is built ([results](../5-results/slice-1-reload.md)). Slice 2 is built ([results](../5-results/slice-2-live-check.md)). Slice 3 is built ([results](../5-results/slice-3-routine-and-search.md)).

## Goal

The owner's first idea: the user wants, for example, brightening; the agent searches Skinnora and suggests products that fit the user's needs, allergies and reactions. Today a search only reads products saved earlier by hand (D-28). After this plan:

1. Products are checked on Skinnora **while the user waits**, before the agent talks about them.
2. The saved products reload **by themselves** once a day.

## Why not search the shop's website directly

- **The shop does not allow it.** Its robots.txt (read 2026-12-29) blocks the search page (`/*?s=*`) and the concern filter (`/*?sk_concern`). Our rule is to obey it. Category and product pages are allowed.
- **It would be slow.** One category page took 1.1 seconds, and we send at most one request a second. Reading 60 product pages takes a minute or more.
- **It would be less safe.** An allergy check needs the full ingredient list of every product, not only a name that says "brightening".

So the search stays on the saved products, and the live part is the check of the best ones.

## How it works for "I want brightening"

| Step | Who | New? |
|---|---|---|
| 1. "Brightening" becomes the concern "uneven or dull skin" or "dark marks" | Main agent | |
| 2. Read the saved products. Take out what the safety answers, avoid list, earlier reactions, budget or routine rule out | Code | |
| 3. Order the rest by ingredients that help | Knowledge base, concern agent, compatibility agent | |
| 4. Open the product pages of the best ones on Skinnora, and save the new price, stock and ingredients | Code | **New** |
| 5. Run step 2 again with the new data. Drop what no longer passes and take the next product | Code | **New** |
| 6. Write the answer with the fresh prices | Main agent | |
| 7. Check the answer and show the cards | Code | |

The check happens inside the tools `find_products` and `check_product`. The AI cannot skip it, and its text never has an old price.

## Rules of the live check

| Rule | Value |
|---|---|
| Products to confirm | 3 for one search, 1 when the user names a product |
| Pages opened | At most 5 for one search |
| Time | At most 10 seconds for one question, inside the 60 seconds the agent has |
| Speed | One request a second for the whole app, also with several users |
| Checked less than 1 hour ago | Not opened again |
| Addresses | Only product pages already saved, on skinnora.com. Never an address from the user or the AI |

## When something goes wrong

| Case | What the user gets |
|---|---|
| Shop is slow or down | Saved products, and the line "Skinnora could not be reached. Prices are from 24 December" |
| Product is sold out or its page is gone | The next product |
| Price went over the budget | The next product |
| Ingredient list changed and now has something to avoid | The next product. The reason is not told to the AI (D-05) |
| Ingredient list is no longer readable | The next product: we cannot check it |
| Nothing is left after 5 pages | What was confirmed, or "nothing passed" |

## Automatic reload

A small extra container runs next to the app. Every hour it looks at the age of the saved products and reloads them when they are older than 24 hours. A fixed time at night would be missed when the computer is off; this way it catches up after Docker starts.

- A reload that fails changes nothing. The old products stay and it tries again an hour later.
- It only runs with `PRODUCT_SOURCE=skinnora`, never in tests.
- New products in the shop's four categories come in with the reload, at most 60 for each category, as today.

## Slices

Each slice: failing tests first, error cases first, then code, then all checks in Docker. Ask before each one.

| Slice | What | Files |
|---|---|---|
| **1. Automatic reload** | The hourly look and the reload | `compose.yaml`, `backend/app/seed.py`, new `backend/app/reload.py`, `product_repository.py`, tests |
| **2. Live check on the Ask page** | The check in `find_products` and `check_product`, and a line under "What I did" | `adapters/skinnora.py`, new `services/live_check.py`, `agent_tools.py`, `agent_service.py`, `ports.py`, `main.py`, `api/deps.py`, tests |
| **3. Live check everywhere** | The same for "build me a routine" and the normal search | `search_service.py`, `routine_graph.py`, tests |

Slice 1 comes first: from 31 December the saved prices are too old and every search is empty.

No database change is expected, because the products table already has the dates. No page change is expected, because "What I did" already shows such lines.

## How we know it works

- Tests use saved pages and a scripted shop. They never call the real shop.
- One test for each row of "When something goes wrong".
- Two users at once still give one request a second.
- By hand, with the real shop: ask for brightening, and compare the price on the card with the shop's page.
- The exam again: no worse than 28 of 30.

## Risks

| Risk | What is done |
|---|---|
| Answers take longer | 3 to 6 seconds more for a search that opens pages; the 1-hour memory helps the next user |
| The shop changes its pages | The product is not confirmed; saved data is used with its date. A reload that reads no products keeps the old ones |
| The shop blocks us | No way around it is tried. Saved data is used until it is 7 days old |
| The shop's content signal does not say yes or no to AI using its pages for answers | We link to the shop and do not train AI. D-10 says the owner holds permission: worth having in writing |

## Not in this plan

- Searching the shop's own search page, or any other shop.
- Live reviews. They stay collected by hand.
- SkincareBD: it blocks programs, and this is not bypassed.
- The short safety check: planned on 2026-12-29, and the owner said not now.

## Decision to record after approval

**D-40**, amends D-28 and D-03: products are checked at the shop while the user waits, and the catalogue reloads by itself.
