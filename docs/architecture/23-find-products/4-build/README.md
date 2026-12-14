# Feature C build plan (Phase 4 draft)

**Status: draft. No code and no tests are written until your "start coding".** The supervisor's written "go" was received (D-30). Needs feature A and slice 3a of feature B (slice 3b is built later, D-25). This is the biggest and riskiest feature.

Slices 4 and 5 from the build order (D-18) are cut into seven, so each one is testable on its own. The order puts a working replace loop **without the AI** first; the AI comes after.

| Slice | Gives the user | Journeys | Rough size (a guess) |
|---|---|---|---|
| [4a Product data](01-slice-4a-product-data.md) | Real Korean products from Skinnora, loaded with `make seed` | none (live spot-check) | 2 days |
| [4b Replace, without AI](02-slice-4b-replace-search-without-ai.md) | "Replace" gives up to 3 safe products, ordered by price | J5, J6, J7 | 2 days |
| [4c Choose and exclude](03-slice-4c-choose-and-exclude.md) | Choose a product (it starts its patch test) or never see it again | part of J1 | 1.5 days |
| [4d AI shortlist](04-slice-4d-ai-shortlist.md) | AI orders the candidates and gives short reasons; labelled fallback when it fails | J1, J8 | 1.5 days |
| [4e Ingredient explanations](05-slice-4e-ingredient-explanations.md) | "Ingredients" shows what each does, with risk notes | ingredients journey | 1.5 days |
| [5a Routine from scratch](06-slice-5a-routine-from-scratch.md) | A whole compatible routine | J13 (first part) | 2.5 days |
| [5b Start the routine](07-slice-5b-start-the-routine.md) | The routine is started one product at a time | J13 | 1.5 days |

Order within this feature: 4a, 4b, 4c, 4d, 4e, 5a, 5b. **The overall build order (D-25) interleaves features:** 4a to 4c, then feature D's 6a, 6b, 7a, 7b, then 4e, 4d, then 6c, 5a, 5b. See the [roadmap](../../08-implementation-roadmap.md). 4d and 4e share no data, so they can swap. Everything else depends on the one before.

## Schedule warning

This feature is about **12.5 days** of the 31.5. Not everything will fit. Days left and the cut order are in the [roadmap](../../08-implementation-roadmap.md), sections 2 and 3. The safety gate, the exclusion lists and their tests are never cut.

## Rules for every slice

Tests first with error cases first, everything in Docker, only the files listed, no commit or push by the AI, results in `../5-results/`, docs updated, report of folders touched and not touched. Tests never call the real Skinnora or the real AI (the fake providers are on by default).

## Things to know

- **The catalogue is preloaded (D-28).** The app never contacts the shop while someone uses it. Run `make seed` at least once a week and the day before a demo; after 7 days without it, search says product information is unavailable.
- **Scraped text is untrusted.** Product names and ingredient text are cleaned (no HTML, capped length) and are only ever sent to the AI as data.
- **Not built here, only prepared:** the reaction history (feature D). Step 5 of the search reads past reports through a function that returns an empty list until feature D connects it. The exclusions table is built here (4c).
- **Choosing starts the patch test.** Choosing a product creates its routine item as `PATCH_TESTING` (the first one) or `PLANNED`. Counting the days, "start using", stopping and check-ins are feature D.
- **Version 1 replaces cleansers, moisturisers, sunscreens and targeted products only.** A toner or essence (`OTHER`) cannot be replaced yet; the screen says so.
- "Add a category" uses the same search as replace, with no product being replaced.
- Time of day for a from-scratch routine is set by code, not the AI: cleanser and moisturiser both; sunscreen morning; a targeted product evening if it holds a retinoid, an acid or benzoyl peroxide, morning if it holds vitamin C, otherwise both. This is my assumption; the reviewer confirms.

## Numbers I chose (please check)

| Choice | Value |
|---|---|
| Stored product name | at most 150 characters, HTML removed |
| AI reason shown | at most 300 characters |
| Candidates tried in the code-picked fallback routine | first 5 per category |
| Pages per category in one seed, searches per hour, AI limits | from the design (60, 10, 30 an hour and 200 a day) |

## Waiting on others, or on you

- **Before 4a:** a look at the real Skinnora pages to fix the category pages and the Korean brand list. You approve both lists before the parser is written.
- **Before 4d:** a Claude Console spend limit and an API key in `.env` (never in chat).
- **Before 4e:** the ingredient table content is drafted from named sources and signed by the reviewer.
- The mapping from the user's top goal to a targeted product category (needs the real site).
- Redo the cost estimate (the old one is about $36 and no longer holds).
