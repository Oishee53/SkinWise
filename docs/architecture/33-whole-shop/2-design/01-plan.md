# Read the whole shop, and show what passed: plan

Status: approved by the owner on 2026-12-30, with the nine brands, and built ([results](../5-results/results.md)).

## What the owner saw (2026-12-30)

"Find a cleanser under 1000 taka" gave nothing. "okay then under 1500" named three cleansers, showed two cards, and the text ended with "Shown: these products are on the user's screen, in this order."

## Causes, checked with the real shop and the saved products

**1. We read at most 60 products per category** (`MAX_PRODUCTS_PER_CATEGORY`).

| Category | On the shop's page | Right kind and size | From a Korean brand on our list | We read |
|---|---|---|---|---|
| Cleanser | 188 | 108 | 84 | 60 |
| Sunscreen | 102 | 87 | 63 | 60 |
| Serum | 265 | 238 | 211 | 60 |
| Moisturiser | 254 | 203 | 172 | 60 |
| **Together** | 809 | 636 | **530** | **240** |

The rest of a page is oils, balms, minis, sets and brands that are not on the list.

**2. Two rules of the reader are too strict.** A foam with "water" in its name is left out (3W Clinic Rose Water Cleansing Foam, The Face Shop Rice Water Bright Cleansing Foam). Some Korean brands are missing from our list.

**3. The filters did the rest, and they worked as meant.** Of the 43 saved cleansers in stock up to 1,500 taka: 24 left out by the safety answers, 7 by the avoid list, 1 without a full ingredient list, 1 is already in the routine, 1 breaks a routine rule. 9 passed. Up to 1,000 taka: 8 by the safety answers, 3 by the avoid list, so none passed.

**4. The third card was lost.** The text said "Abib Deep Clean Foam Cleanser"; the full name goes on with "Sedum Hyaluron Foam". Code only recognises full names.

**5. Our own instruction came out in the answer.** The "Shown:" sentence is from the instructions added with feature 32.

**6. "We have no information about a cleanser under 1000"** is unclear: we looked, and none passed.

## The fix

| Slice | What |
|---|---|
| **1. The answer** | A shortened name still gets its card, when it fits only one product found. "Shown: ..." is taken out of the text by code. When nothing passes, code says it: "11 cleansers under 1,000 taka are in our list, but none passed your checks. The cheapest that passes costs 1,020 taka." It says "your checks" and not which one, because the AI must not know (D-05). When more passed than are shown: "9 passed. These are the best 3." "Show me more" then gives the next ones |
| **2. The whole shop** | No limit of 60; a safety stop at 400 per category. The "water" rule only for cleansing water. The reload then takes about 12 minutes instead of 5, once a day in the background, still one page a second. While it runs, searches use the saved products |
| **3. More Korean brands** | Add, if the owner agrees (D-19): Eqqualberry, Mary&May, beplain, Kaine, A'pieu, Carenel, Fully, W.Skin Laboratory, Jigott. The shop's page must not name another country |

Not changed: the safety, avoid-list and routine filters. Brands that are not Korean (CeraVe, The Ordinary, Simple) stay out (D-19).

## Tests, written first

Error cases: a short name that fits two products gets no guessed card; the "none passed" sentence never gives the reason; a list page that fails keeps the saved products; the safety stop works. Then the cases above, all tests in Docker, one real reload, and the owner's two questions in the real chat.
