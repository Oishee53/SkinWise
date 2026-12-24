# Real products, shop links, reviews and a free AI key

Date: 2026-12-24. Status: **approved by the owner ("Start all four steps") and built on 2026-12-24.** Results: [results.md](../5-results/results.md).

## What the owner asked for

1. A free AI key instead of the paid Claude key.
2. Real products from skincarebd.com and skinnora.com, with links.
3. A summary of good and bad reviews for each suggested product.
4. No medical reviewer, supervisor or code reviewer. Recorded as D-32 when this plan is approved.

D-32 means nobody qualified has checked the safety rules. They stay switched on and are still called drafts in the docs. The app must not say or suggest that a doctor or dermatologist approved them.

## What I found (checked 2026-12-24)

### Skinnora: works, but our fetcher does not

21 product pages read, one request a second, using our own app name.

| Check | Result |
|---|---|
| Price and stock | On all 21 |
| Ingredient list | Found on 18 of 21 by a rough check |
| Brand field in the page data | On **0 of 21**. Our fetcher skips a product with no brand, so today it would load **nothing** |
| Category addresses in our code | Do not match the shop's own category list |
| Products listed | Creams 253, serums 265, sun protection 101, cleansing foam 12 |
| Star rating | On 16 of 21, always from exactly 3 ratings, 4.67 or 5.00 |
| Written reviews | On **0 of 21**. Each page says there are no reviews yet |

`robots.txt` allows general reading, says search use is fine and AI training is not. It blocks a list of AI training robots by name. D-10 records that the owner has the shop's permission.

### SkincareBD: blocks automated reading

Every address, even `robots.txt`, returned "403 Just a moment..." (a robot check). We do not get around it. Product addresses do appear in normal web search, so the app can **link** to a product there. It cannot know the price, stock or ingredients.

### Reviews: must come from other sites

The shops have almost none. Public reviews exist elsewhere. Example, COSRX Ceramide Skin Barrier Moisturizer: an Ulta customer said it hydrated but caused breakouts; a NewBeauty editor used it for about a year and liked it.

### Free AI keys

| | Groq (recommended) | Google Gemini |
|---|---|---|
| Card needed | No, only to upgrade | Free tier available |
| Over the limit | Error, no charge | Not checked |
| Our data | Not kept by default; may be logged up to 30 days for faults or abuse. This can be switched off | Used to improve Google products; people may read it. Google says not to send sensitive or personal information |
| Fixed answer format | Yes (`openai/gpt-oss-120b`, strict mode) | Not checked |
| Limits | 100 requests a day, 8,000 tokens a minute in Groq's docs. The page is unclear about which plan this is; the account's Limits page is exact | Differs by model |

**Choice: Groq**, because users type about skin reactions, which is health information.

## What I will build

### Step 1: real Skinnora products

- Correct the category addresses and read further list pages (up to 60 products per category, as now).
- Take the brand from the start of the product name, only if it is on the Korean brand list. Other brands are skipped (D-19).
- Read the ingredient list from the real page layout. No readable list still means never suggested.
- After a real load, sample products stop appearing in searches.
- Prices older than 7 days are already treated as out of date, so `make seed` must be run weekly.

### Step 2: links and reviews

- The card shows "See it at Skinnora", and "See it at SkincareBD (check the price there)" when we have the exact same product and size.
- A checked file in the code holds review notes for about 40 products (about 10 per category). Each note has: good or bad, a short summary in our own words, who said it (for example "an Ulta customer"), the link and the date read.
- The card shows "People liked" and "People complained about", with links, and says these are personal opinions, not medical advice.
- Products without notes say "We have not found reviews yet". The AI never writes or guesses a review.
- Reviews never change the safety filter or the order.

### Step 3: Groq

- New setting `LLM_PROVIDER=groq` and `GROQ_API_KEY` in `.env`. Claude stays available.
- Same three AI jobs, same answer checks, same fallback to code.
- Send fewer products and ingredients to fit the free limit. Set the daily limit to 90.
- A full routine from scratch needs up to 5 calls at once and may pass the per-minute limit. The part that does not fit uses the normal code order.

### Step 4: small missing parts

"I have stopped using it" on a clash; the "test tools are on" banner; the three missing limit tests.

## Files

`backend/app/`: `adapters/skinnora.py`, new `adapters/groq_llm.py`, `adapters/llm.py`, `config.py`, `main.py`, `seed.py`, new `reference/product_reviews.py`, `services/catalogue_service.py`, `services/shortlist_steps.py`, `domain/url_guard.py`, `api/schemas.py`, `api/searches.py`. `frontend/src/`: `components/product-card.tsx`, `styles.css`, generated types. Also `.env.example`, `compose.yaml`, tests, docs. Step 4's files are listed before that step starts.

## Tests (first, error cases first, in Docker)

- Page with no brand, unknown brand, no ingredient list, no price; list page with no next page; address outside the shop.
- Review note with no source is refused; product with no notes; SkincareBD link to another host is refused.
- Groq: no key, limit reached, time-out, broken answer. Each falls back to code.
- Tests use saved, shortened pages. They never call the shops or Groq.

## Done when

- `make seed` loads real products in all four categories, and I report how many were loaded and skipped and why.
- A search shows real products with working links, and review notes where we have them.
- All tests pass. With the owner's key in `.env`, one real Groq call for each AI job works.

## Not included

Reading SkincareBD automatically, live review search, product photos, non-Korean brands, deployment.
