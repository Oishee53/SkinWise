# Research 04: Product data and regulation in Bangladesh

Used by: A1 budget and place, B1 search, hard filters (budget, origin, stock), C1 product cards.
Status: first pass. Weakest area so far; needs more work.

## Where product data could come from

| Option | Pros | Cons |
|---|---|---|
| Local online shops named in the flowchart (e.g. "Skinsora", "SkincareBD") and brand sites | Real BDT prices and stock | Need to check each site's terms of use before scraping; ingredient lists may be missing or copied wrong |
| Open Beauty Facts (see research 03) | Open licence, API | Unknown coverage of Bangladeshi market; no prices or stock |
| Own curated database (team adds products by hand) | Highest quality, verified ingredients | Slow to build, needs maintenance |
| Live web search by the AI agent | Wide coverage | Hard to verify; risk of wrong prices or ingredients |

**Proposal:** version 1 uses a small curated database (verified ingredient lists, "last verified" date) plus approved shop sites for price and stock. Live web search only to suggest new products for human review (matches B1 note "new websites go to review").

## Cosmetics regulation in Bangladesh

Sources disagree; no official DGDA page found yet.

| Claim | Source | Confidence |
|---|---|---|
| Drugs and Cosmetics Act 2023 brought cosmetics under DGDA licensing and registration | [OGR Legal](https://resource.ogrlegal.com/posts/2023-09-25-bangladesh-first-regulations-cosmetics/), [VDB Loi](https://www.vdb-loi.com/?p=4272) | Medium (law firms) |
| Producers need licences from both BSTI and DGDA | [TBS News](https://www.tbsnews.net/thoughts/rise-made-bangladesh-cosmetics-962596) | Low to medium |
| Mandatory registration and quality control are weak in practice | [The Daily Star](https://www.thedailystar.net/supplements/glow-economy/news/regulatory-gaps-hold-back-global-competitiveness-3881706) | Medium (news) |

**Why it matters:** if registration is weak, counterfeit or mislabelled products are a real risk. SkinWise should prefer official brand stores and authorised sellers, and show where the ingredient list came from.

## Still to research

- Official DGDA site (dgda.gov.bd): prohibited / restricted ingredient list, labelling rules.
- Terms of use of each candidate shop site.
- Whether any Bangladeshi shop offers an API or product feed.

## Open questions for the owner

1. Which shops are "approved" for version 1?
2. Curated database, live search, or both?
3. Who verifies a product's ingredient list before SkinWise recommends it?
