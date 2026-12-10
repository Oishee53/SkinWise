# Design review 2 (Phase 3)

Date: 2026-12-10. Four independent reviewers read the documents: security (SEC2), reliability (REL2), cost and time (COST2), simplicity (SIM2). It covers what changed after the [first review](02-design-review.md): D-17 to D-26. No code exists, so nothing was run.

**How far it was checked:** "Yes" in the Checked column means the author of the plans re-read the document lines and the problem is there. "No" means the finding rests on the reviewer alone. No diagram was rendered. Not checked by anyone: real Skinnora pages, Claude SDK behaviour, real token counts.

**Status: sections A, B and E were fixed in the documents on 2026-12-10 (D-27). The fixes have not had a second review.** Cut D1 was accepted the same day (D-28). Section C and cuts D2 to D6 wait for the owner. After the fixes and D1 the loop is 21 days and the total 31.5.

## A. Safety (fixed)

| Id | Severity | Problem | Proposed fix | Checked | From |
|---|---|---|---|---|---|
| A1 | Critical | A warning sign found in a typed message blocks nothing until the user answers the yes/no question. Closing the tab leaves search, choose and start open | Save a pending question that fails the safety gate until answered; show the keyword result before the AI is called | Yes | REL2-1, SEC2-4 |
| A2 | Critical | "Start using" checks only the gate and 7 days. A retinoid chosen before the user says "pregnant" can still be started | Run the full choose re-check at start | Yes | SEC2-1, REL2-2 |
| A3 | High | A stop from R-DERM-07 (blisters, severe pain, widespread redness, intense itching) is cleared by a safety form that never asks about those signs | After a reaction stop, the form asks the R-DERM-07 question again | Yes | SEC2-2 |
| A4 | High | A reaction to the user's own pasted or name-only product excludes nothing, so the same product can be suggested | Keep the product name on the report and drop catalogue products whose normalised name matches. **Limit left:** a differently spelled name is not caught | Yes | SEC2-3, REL2-5 |
| A5 | High | The "add no strong active" half of R-UNK-01 has no test. A short pasted list is saved as unknown, losing a recognised active in it | Keep the tags from a partial list; test search, choose and plan | Yes | SEC2-6 |
| A6 | High | The roadmap says everything after day 20.5 can be dropped, including slice 3b with most routine rules. Slice 5a uses them but does not list 3b | Build all routine rules in 3a; never cut them | Yes | SEC2-7, COST2-5, SIM2-6 |
| A7 | High | The skin condition question allows one answer, so a user with eczema and perioral dermatitis can pick eczema and get products (introduced with D-26) | Allow several answers; any perioral choice stops | Yes | SEC2-11 |
| A8 | High | Keyword tests leave out some warning signs (dizzy, confused, passing out, mouth or eye sores, widespread redness, intense itching, golden crusts). 05 also promises a check on a check-in text box that no slice builds | One keyword test per sign in the rule file; remove the check-in box from 05 and 07 | Yes | SEC2-5 |
| A9 | Medium | Ingredient names the user pasted are sent to the AI, although the docs say no typed text is sent | Send only names found on known lists | Yes | SEC2-10 |
| A10 | Medium | A from-scratch plan is not checked against products the user still uses | Check each planned start against everything still in use | Yes | SEC2-9 |
| A11 | Medium | "Change" on a report does not say what happens after a red flag, and no test covers another user's report | Editing never lifts a red-flag exclusion; add the ownership test | No | SEC2-8 |
| A12 | Medium | Replace or add allows a second new product while the first waits for its check-in (R-ONE-01) | Apply the unlock rule to every new choice | Yes | REL2-12 |

## B. Stuck states and bugs (fixed)

| Id | Severity | Problem | Proposed fix | Checked | From |
|---|---|---|---|---|---|
| B1 | High | A planned routine locks for good if a step is stopped before its first check-in | A stopped step can be skipped or replaced, however it was stopped | Yes | REL2-3 |
| B2 | High | Planned products unlock after at least 17 days, but price and stock are usable for only 7 | Refresh the product before the re-check; say clearly if the shop is down | Yes | REL2-4 |
| B3 | High | With pick lists only (no slice 6c), a report on the wrong product leaves it stopped for good | Restoring the earlier status moves into 6b | Yes | REL2-6 |
| B4 | Medium | Check-ins of stopped items are never cancelled | Cancel open check-ins on `STOPPED`; test it | Yes | REL2-7 |
| B5 | Medium | No document says which item statuses the routine check counts | State them for each caller | Yes | REL2-8 |
| B6 | Medium | Slices 7a and 7b test planned items, which only slice 5b creates | Move plan unlock, order, tests and migration to 5b | Yes | REL2-9, SIM2-4 |
| B7 | Medium | The 30-candidate limit applies before filtering, so a strict user can always get "no match" | Filter all cached products first; fetch more within the time limit | Yes | REL2-10 |
| B8 | Medium | A hung search can block new ones | Expire old runs when a new search is posted | No | REL2-11 |
| B9 | Low | Check-in details are promised as deletable, but no delete endpoint is planned | Add the endpoint and its ownership test | Yes | SEC2-12 |

## C. Time and money

| Id | Severity | Problem | Checked | From |
|---|---|---|---|---|
| C1 | Critical | The loop needs 20.5 days; 13 to 31 December is 19 (16 with a rest day). The reviewer says 29 to 31 December were also reserved for end-to-end tests and the report | Days yes; reservation no | COST2-1 |
| C2 | High | Slice sizes leave out reviews, Docker checks and fixing. The reviewer guesses 3 to 6 more days on the loop | Yes (the sizes say so) | COST2-2, COST2-3 |
| C3 | High | The first AI call comes after day 24, so a likely version 1 of an "AI skincare agent" has no AI | Yes | COST2-4 |
| C4 | Medium | API testing is estimated at $8 to $116; the spend limit is $50. Token counts are assumed, not measured | No | COST2-7 |
| C5 | Medium | Hand checks of the from-scratch routine exceed 30 calls per user per hour, and then silently test the fallback | No | COST2-8 |
| C6 | Medium | It is not written whether retries and fallbacks count toward the call limits | No | COST2-9 |

The fixes in A and B added about 2.5 days (the figures in this table are from before them).

## D. Cuts that need the owner's decision

D1 is done (D-28). It changes two fixes above: B2 no longer refreshes a product at unlock (its stored data must be within the age limits), and for B7 the limit is now the catalogue itself (up to 60 pages per category per seed). B8 no longer applies.

None of these weakens a stop, an exclusion or its tests. Day figures are reviewer guesses and overlap.

| Id | Cut | Saves | Changes |
|---|---|---|---|
| D1 | **Done.** Fill the catalogue only with `make seed`; run the search as a normal request, with no background task or polling | about 1.5 days, inside the loop | D-10, D-03 |
| D2 | From-scratch routine and typed reaction chat are not in version 1 | about 5 days of the total, none of the loop | D-17, part of D-20, D-22 |
| D3 | One review per feature, plus separate ones for the safety slices (2b, 4b, 4c, 6b) | 2 to 3 days not yet counted | Playbook practice: ask the supervisor |
| D4 | Drop name search from 3b | about 0.5 day | Slice 3b |
| D5 | Drop fields no rule reads: reaction onset, strength, "eased after washing"; check-in days and times per week | about 0.5 day | D-22 fields |
| D6 | Fewer repeated browser tests; ingredient explanations as a data file; only the daily AI limit | about 1 day | 07, slice 4e, 06 |

The cost reviewer also sketched two harder plans: **17.5 days** (hand-entered catalogue, no live fetching, no AI, no from-scratch, current-product warnings deferred) and **16 days** (also suggests only cleanser, moisturiser and sunscreen). Even 16 days leaves no room for reviews or fixes.

## E. Stale text (fixed)

- [Feature D README](../../24-after-you-start/README.md) still asks to confirm the red-flag exclusion (settled by D-26).
- Two feature build READMEs say 22 days are left; the roadmap says 19.
- Check-in timing is "after the patch test" in the flows and "after starting use" in the feature D plan.
- The API key is due "before slice 4" in the decisions and "before 4d" in the roadmap.
- The roadmap says its cut order matches feature C's list; it does not.
