# Knowledge base and agent team: results

Date: 2026-12-27. Design: [01-design.md](../2-design/01-design.md). Decisions: D-35, D-36, D-37.

## What the user sees

- Each card says which ingredient helps with which concern, how good the evidence is (with a link) and when it is low in the list.
- Each card says how the product goes with what the user already uses.
- "How the agents chose" lists what each agent did, also when one was not available.
- "I am allergic to ..." leads to the profile and is not sent to the AI.

## Checks (Docker)

| Check | Result |
|---|---|
| Backend lint, format, types | Pass |
| Backend unit tests | 882 passed |
| Backend integration tests | 226 passed |
| Web lint, types, build, generated API types, page tests | Pass |
| Browser journeys | 31 passed |

## Real catalogue, no AI

| Goal | First serum |
|---|---|
| Dark marks | Arbutin + niacinamide, azelaic acid, tranexamic acid + niacinamide |
| Fine lines | Retinol serums |
| Uneven, dull | Vitamin C serums |
| Dryness | Ceramide, hyaluronic acid and glycerin serums |
| Oiliness | Niacinamide serums |

Before, all of these came in nearly the same (price) order.

## Real AI (Groq)

| Question | Result |
|---|---|
| Whole routine for wrinkles | Four specialists at the same time, each under 1 second, then the compatibility agent: 3.0 seconds in all. Retinol serum with a sunscreen in the set |
| Serum for dark spots under 2000 taka, retinol serum in use | Concern agent and compatibility agent at the same time, 1.7 seconds. 16 serums left out because they clash with the retinol |
| Four more single questions (acne, dry skin, oily skin, wrinkles), 20 seconds apart | Both agents answered every time, 1.4 to 3.9 seconds. One waited shortly for the minute limit |

**Not seen with the real AI:** the main agent and the routine agent. The daily limit of their model (100 calls) was used up, so code did their part. Both are tested with a scripted AI only.

## Mistakes found by trying it for real

| Mistake | Fix |
|---|---|
| A whole routine could never hold an acid or retinoid serum | Checked as a set, with its sunscreen |
| Alternatives were compared with each other: "You would use it twice" | Only compared with products in use |
| Azelaic acid serum and azelaic acid cream in one routine | A strong ingredient is used once |
| Four helpers together were over the 8,000 tokens a minute | Smaller answers, and one short wait |
| Now and then the model writes broken JSON, and that agent was skipped | One more try |
| "under 2000 taka" was not understood without the main AI | Read by code |
| Azelaic acid for breakouts was marked "good" | Now "some": the Cochrane review rates most of the evidence as low quality |

## Limits

- The knowledge base is a draft from public studies; nobody medical checked it (D-32). Ingredients without a source are left out (allantoin, zinc PCA, beta-glucan, squalane).
- Shops do not print percentages. How much is in a product is a guess from its name and the order of the list.
- "One strong ingredient is enough" is our own careful default, without a source.
- Some PMC pages refuse automatic reading; for those, title and abstract were read, not the full text.
