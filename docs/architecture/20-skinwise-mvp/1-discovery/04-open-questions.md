# 04 Open questions for the supervisor

SkinWise: an AI skincare agent for adults (18+) in Bangladesh, using Korean products. A user with a routine can replace a product that fits it; a user without one gets a whole routine, started one product at a time. Fixed rules decide safety; red flags end the journey with "get help" or "see a dermatologist". Prototype with test data only. Deadline: 31 December 2026.

**How to answer:** write "OK" to accept the suggested answer, or write your own. Please reply by **12 December** so design and approval stay on schedule.

## A. Needed before any code (blocks the "go")

**Update 2026-12-13:** the owner reports that the written "go" was received (D-30). Any answers that came with it are not recorded below yet.

| # | Question | Suggested answer | Your answer |
|---|---|---|---|
| 1 | Who reviews and signs the medical safety rules? | You name one dermatologist or pharmacist. Until they sign, test data only. | |
| 2 | Are the version 1 scope and build order acceptable? In order: Docker skeleton; skin profile, safety questions, safety gate, doctor screen; current routine and its check; replace a product with ingredient explanations; whole routine from scratch; patch test, reaction stop and a typed chat for reporting reactions; check-in. Later: Japanese products, free-text requests, an AI guess at a reaction's cause. | Yes. Whatever is finished and tested on 31 December is version 1. If it does not all fit, the first parts to wait are the whole routine from scratch, the AI shortlist and the typed reaction chat; the loop of find, patch test, reaction and check-in must work first. Is that acceptable? | |
| 3 | May these be sent to a foreign AI API (Claude), test data only: skin details (type, acne-prone, sensitive, goals), ingredient names, and the message a user types to report a reaction (with the names of their routine products)? Pregnancy, medicine and condition answers are not sent, though a typed message could mention them. | Yes for the prototype. No name, email or photos. Decide again before any real user. | |
| 4 | Are UK NHS, US AAD and EU ingredient lists acceptable sources for the rules? | Yes, unless there is a Bangladeshi clinical source you prefer. | |
| 5 | Is a written report or presentation needed besides the working app? | The project docs plus a short final report. | |
| 23 | May version 1 have no real test users? Patch test plus first check-in takes 17 to 20 days, too long to fit after building. | Yes: the developer tests it on test accounts, moving the date forward in the app. | |

## B. Medical rules (for the reviewer)

| # | Question | Suggested answer | Your answer |
|---|---|---|---|
| 6 | Breastfeeding and trying to conceive: same rules as pregnancy? | Yes. | |
| 7 | Salicylic acid, benzoyl peroxide and AHA acids in pregnancy: allowed up to what percent? | Exclude all three until the reviewer sets a limit. | |
| 8 | After isotretinoin, how long before exfoliants, retinoids or peels? (Sources say 6 or 6 to 12 months.) | 12 months, the more careful value. | |
| 9 | The user has a prescription skin product: what may SkinWise add? | No actives; only gentle cleanser, moisturiser, sunscreen; "ask your prescriber". | |
| 10 | Who signs the ingredient safety lists (which names count as a retinoid, acid and so on) and the routine rules? Draft: no retinoid with acids; vitamin C in the morning and retinoid at night; no benzoyl peroxide with a retinoid at the same time; one strong active per time of day; a moisturiser with drying products; sunscreen with retinoids or acids. Also the wording of the warning for products the user already uses (R-CUR-01: "ask your doctor or pharmacist", never "stop"). | We add sources; the reviewer corrects and signs. | |
| 11 | Check-in timing | Basic products: day 10. Acne actives: week 6 and 12. Dark-mark products: week 8. | |
| 12 | Patch test: mandatory for every product? How long? | Yes, every product; twice a day for 7 to 10 days (as on the AAD page). | |
| 13 | Users 50+: any special rule? | Prefer gentle, hydrating products; no other change. | |
| 22 | Sensitive skin: what should it change? | Exclude fragrance. | |

## C. Product behaviour

| # | Question | Suggested answer | Your answer |
|---|---|---|---|
| 14 | The flowchart lane says D1 to D3, but there is no D3 screen. Is one needed? | No D3 in version 1. | |
| 15 | The flowchart mentions a C4 result that does not exist. | It means C3 (review my routine), which is after version 1. | |
| 16 | The search finds no suitable product. What should the user see? | "No safe match within your limits", with the option to change budget or preference. | |
| 17 | Safety information is missing: how should it be handled? | No follow-up questions: a skipped question gives the careful result. | |
| 18 | Disclaimer wording | "SkinWise gives general guidance, not a diagnosis or medical advice." on first launch, results and doctor screens. | |

## D. Data and law (needed before real users, not for the prototype)

| # | Question | Suggested answer | Your answer |
|---|---|---|---|
| 19 | Is the Personal Data Protection Ordinance 2025 in force, and must health data stay in Bangladesh? | Needs a legal check before real users. | |
| 20 | How long is reaction history kept? | Until the user deletes it, at most 12 months without activity. | |
| 21 | Product data: Korean products fetched from Skinnora on request with a cache (permission held by the project owner). Any other approved shop, for example for Japanese products? | Skinnora only in version 1, Korean products only. Ingredient meanings come from our own reviewed table. | |

## Our own remaining research (no answer needed from you)

- Stronger sources for the rules marked partly or careful default in [09-safety-sources.md](../../09-safety-sources.md).
- The NICE acne guideline.
- Official DGDA cosmetics rules.
