# Results: after you start (slices 6a to 7b)

Built and tested together with features B and C on 2026-12-20. Full results, test output and what was not verified: [`22-my-routine/5-results/results.md`](../../22-my-routine/5-results/results.md).

Feature-specific notes:

- A tapped warning sign, a keyword in a typed message and a warning sign at a check-in all record a stop, stop the product and exclude it (RED_FLAG). The keyword check runs before any AI call and works with the AI down (integration test).
- A waiting reaction question closes the safety gate and cannot be deleted until answered (decision B-04).
- After a reaction or check-in stop, the safety form requires R-DERM-07 until the next proceed (decision B-02).
- Audit and fixes of 2026-12-23: [`audit-2026-12-23.md`](audit-2026-12-23.md).
- Deleting the last report without a warning sign restores the product's earlier status, unless that would make a second patch test.
