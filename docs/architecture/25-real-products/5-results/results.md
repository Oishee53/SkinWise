# Results: real products, shop links, reviews and a free AI

Date: 2026-12-24. Plan: [01-plan.md](../4-build/01-plan.md). **All four steps are built.** Not committed.

## What works now

| Step | Result |
|---|---|
| 1 Real products | 236 real Skinnora products. 229 have a full ingredient list; 213 of those are also in stock with a price. One of them contains hydroquinone and is always blocked by the existing rule. Sample products are gone from searches |
| 2 Links | Every suggestion links to its Skinnora page. 27 products also link to SkincareBD |
| 2 Reviews | 42 products (35 different, the rest are other sizes) show what buyers liked and disliked, with a link. All others say "We have not found reviews yet" |
| 3 Free AI | Groq, `openai/gpt-oss-120b`. Search, whole routine and reaction reading were each tried for real with test data |
| 4 Small parts | "I have stopped using it" on a clash, "Test tools are on" note, and tests for the three limits |

## Real numbers

- Loading the shop takes about 5 minutes (one page a second). Pages skipped: 4, brand not on the Korean list.
- Groq account limits, read from its answers: **100 calls a day, 8,000 tokens a minute**. Our own limit is 90 a day.
- One search is 1 call, about 2,600 tokens, 1.2 s. A whole routine is 5 calls and took 2.3 s.
- So the free key is enough for about 90 searches or 18 whole routines a day, for all users together. Two people building a routine in the same minute will pass the limit. The app then uses its own code order and says so.

## Problems the real data showed (all fixed, test first)

| Problem | Why it mattered |
|---|---|
| Only the first piece of an ingredient list was read | An ingredient to avoid could be missed |
| "Salicylic Acid (BHA; 2%)", "Perfume/Fragrance" and brackets that never close got no safety tag | A product could pass a filter it should fail |
| Some pages list only the main ingredients | Now stored as "no list", so never suggested |
| The AI saw only the 8 cheapest products, almost all one brand | It now sees different brands first |
| A whole routine needed about 13,000 tokens | Now 4 products per category and 10 ingredients each. The safety filters still read the full lists |
| Names showed `&amp;` and "I'm From I'm From" | Looks |

## Decisions made while building

- Review source: the public pages of one UK Korean-skincare shop on reviews.co.uk. Summaries are in our words, without names. Reviews that were paid for are left out.
- Reviews from buyers the site did not verify are used mainly for complaints, and are labelled "not verified". Most verified reviews there are very positive, so without these the card would look too good.
- A SkincareBD link is added only when the title of its page in web search is the same product and size. That shop blocks automated reading, so **nobody has opened these 27 pages from here**. The price there is not known.
- Relief Sun Rice + Probiotics has no SkincareBD link: its page there is now titled "Rice + Niacinamide", which may be a different formula.

## Not done, and limits

- Reviews are fixed text, read once on 2026-12-24. They do not update by themselves.
- AI reasons are made by a model and can be odd (seen once: "Patch test first if you react to fragrance-free claims"). They are labelled as AI and never decide safety.
- The app does not print token use in its log when running normally; the numbers above came from a separate check.
- Not listed: minis, non-Korean brands, toners. Kept to 60 products per category (the whole category since [feature 33](../../33-whole-shop/5-results/results.md)).
- **No qualified person has checked the safety rules (D-32).** They are still drafts.

## Needed from the owner

1. Run the load again every week. After 7 days prices count as old and nothing is suggested:
   `docker compose exec api python -m app.seed`
2. Click a few SkincareBD links and report any wrong one.
3. In Groq, keep "Zero Data Retention" switched on.

## Tests

Final run on 2026-12-24, in Docker, on the finished code:

| Part | Result |
|---|---|
| Backend (with lint and types) | 469 passed |
| Screens | 111 passed |
| Browser journeys | 27 passed |

The tests use sample products and a fake AI. They never call the shop or Groq.
