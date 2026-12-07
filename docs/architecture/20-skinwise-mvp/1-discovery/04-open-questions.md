# 04 Open questions for the supervisor

SkinWise: an AI skincare agent for adults (18+) in Bangladesh. Fixed rules decide safety; red flags end the journey with "get help" or "see a dermatologist". Prototype with test data only. Deadline: 31 December 2026.

**How to answer:** write "OK" to accept the suggested answer, or write your own. Please reply by **12 December** so design and approval stay on schedule.

## A. Needed before any code (blocks the "go")

| # | Question | Suggested answer | Your answer |
|---|---|---|---|
| 1 | Who reviews and signs the medical safety rules? | You name one dermatologist or pharmacist. Until they sign, test users only. | |
| 2 | Are the version 1 scope and build order acceptable? In order: Docker skeleton; profile, safety questions, safety gate, doctor screen; AI search and one product; ingredients; patch test and reaction chat; reaction findings; check-in; full routine plan only if time. | Yes. Whatever is finished and tested on 31 December is version 1. | |
| 3 | May some health-related text (test data only) be sent to a foreign AI API (Claude)? The user's typed request and reaction symptoms are sent; pregnancy, medicine and condition answers are not. | Yes for the prototype. No name, email or photos. Decide again before any real user. | |
| 4 | Are UK NHS, US AAD and EU ingredient lists acceptable sources for the rules? | Yes, unless there is a Bangladeshi clinical source you prefer. | |
| 5 | Is a written report or presentation needed besides the working app? | The project docs plus a short final report. | |
| 23 | One success goal is "5 to 10 test users finish find, patch test and check-in". Patch test plus first check-in takes 17 to 20 days, too long to fit after building. May we change it? | Yes: show it with scripted walkthroughs on test accounts, moving the date forward in the app. | |

## B. Medical rules (for the reviewer)

| # | Question | Suggested answer | Your answer |
|---|---|---|---|
| 6 | Breastfeeding and trying to conceive: same rules as pregnancy? | Yes. | |
| 7 | Salicylic acid and benzoyl peroxide in pregnancy: allowed up to what percent? | Exclude both until the reviewer sets a limit. | |
| 8 | After isotretinoin, how long before exfoliants, retinoids or peels? (Sources say 6 or 6 to 12 months.) | 12 months, the more careful value. | |
| 9 | The user has a prescription skin product: what may SkinWise add? | No actives; only gentle cleanser, moisturiser, sunscreen; "ask your prescriber". | |
| 10 | Who writes and signs the ingredient safety lists (which names count as a retinoid, acid and so on) and the clash and timing rules? | We draft with sources; the reviewer signs. | |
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
| 21 | Product data: fetched from Skinnora on request with a cache (permission held by the project owner). Any other approved shop? | Skinnora only in version 1. SkincareBD blocks automated access, so it is not used. | |

## Our own remaining research (no answer needed from you)

- An adult source for fever with a spreading rash.
- Sources for the rules on recent skin procedures, eczema and rosacea, other skin conditions, and sunscreen with acids.
- Official DGDA cosmetics rules.
