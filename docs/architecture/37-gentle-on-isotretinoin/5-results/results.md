# Gentle products while taking isotretinoin: results

Built on 2026-12-31 after the owner approved it in the chat. Decision D-46. The rule is a draft, like every safety rule (D-32).

## Why

"Taking isotretinoin now" was a full stop. NHS and a clinic page the owner found advise a simple gentle routine during treatment, so the stop gave the user no help.

## What works now

| Answers | Result |
|---|---|
| Taking isotretinoin, not pregnant | R-ISO-02: go on, with gentle basics only |
| Taking isotretinoin, and pregnant, breastfeeding, trying, or that question skipped | R-DERM-06: stop, contact the prescriber now |
| Taking isotretinoin and a warning sign, or perioral dermatitis | Still a stop, as before |

Gentle basics means:

- Cleanser, moisturiser and sunscreen. No targeted products.
- No exfoliating acids, salicylic acid, retinoids, benzoyl peroxide, fragrance or drying cleansing agents.
- No basic whose name says it is a treatment (azelaic acid, dark spot, blemish, vitamin C, peel and so on). The shop files a 20% azelaic acid cream as a moisturiser.
- Only sunscreens whose name states SPF 30 or more.

The note about the gentle routine and the prescriber is on the caution screen and on every product. The AI is not told why products are missing (D-05).

The rules version is now 2026-12-31, so every user does the safety check once more.

## What is left in the shop (2026-12-31, in stock, before budget and avoid list)

| Kind | Products |
|---|---|
| Cleanser | 22 |
| Moisturiser | 88 |
| Sunscreen | 26 |

## Tests (in Docker)

| Check | Result |
|---|---|
| New tests before the code | 26 failed, as expected |
| Backend lint and types | Passed |
| Backend unit and integration tests | 1,135 and 384 passed |
| Web lint, types, build and unit tests | Passed (no frontend file changed) |
| Browser journeys | 33 passed, 1 of them new |
| AI exam | Not run |

Tried in the real app with a throwaway account (deleted): the skipped pregnancy question stops the check and the search; without it the chat gave a cleanser, a moisturiser and an SPF 50 sunscreen; "can I use retinol?" was answered "Not for you now". In the first try the free AI limit was reached, so the fixed fallback text was shown with the products.

## Known limits

- The treatment check and the SPF check read the product name. A treatment with a harmless name is caught only by its ingredients, and 12 sunscreens without an SPF in the name are left out though some may be fine.
- The clinic page also says to avoid plant extracts. Not done: one clinic's advice, and it would remove a lot of Korean products.
- Two NHS hospital leaflets could not be read and are not used as sources.
- SkinWise does not sell or suggest lip balms; it only mentions one.
