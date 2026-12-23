# Results: find products (slices 4a to 5b)

Built and tested together with features B and D on 2026-12-20. Full results, test output and what was not verified: [`22-my-routine/5-results/results.md`](../../22-my-routine/5-results/results.md).

Feature-specific notes:

- The local catalogue is the labelled sample (decision B-09). The real Skinnora fetch is DRAFT and has not run.
- With the AI down (fake switch), results come in price order with the banner "AI explanation is unavailable. Products are ordered by price." (integration test passes; the browser journey passes since 2026-12-23).
- Results never include a product the user could not then choose (decision B-07).
