# Design review (Phase 3)

Date: 2026-12-07. Four independent reviewers read the documents: security (SEC), reliability (REL), cost (COST), simplicity (SIM). 45 findings, many overlapping. No code exists, so nothing was run.

**How far it was checked:** the main document gaps were re-read and confirmed before fixing. The fixes themselves have not had a second review, and the changed diagrams were not rendered. Not checked by anyone: medical sources, real Skinnora pages, Claude SDK behaviour, token counts.

**Status words:** Fixed (in the design docs), Owner (needs a decision below), Later (deferred, with when), Not adopted (with why).

**Scope changed on 2026-12-08, after this review** (D-17 to D-21): two buttons, current routine, compatibility rules, parallel shortlists, Korean products. Those parts have **not** been reviewed. The new scope also drops free-text requests and the AI reaction guess (SIM-6, now largely adopted) and replaces D-16. Slice numbers below refer to the old order, and the cost estimate no longer holds. The owner then answered D-14 differently: reports are saved without a tick and the product is shown with a warning, which replaces the SEC-12 fix. The owner also chose a typed reaction chat read by the AI (D-22), so findings that relied on "no free text goes to the AI" need a fresh look.

## Main problems found

1. A later red flag did not cancel an earlier "proceed", so products could still be searched.
2. Ingredient exclusions depended on an explanation table, so an unlisted or unloaded name passed.
3. The reaction chat did not ask about eye injury.
4. Choosing a product did not re-check safety.
5. A broken shop page could look like "no safe match" and push the user to relax limits.
6. A success goal cannot be met in the time available.

## Every finding

| Findings | Severity | Topic | Status | Where or why |
|---|---|---|---|---|
| SEC-1, REL-1, SIM-3 | Critical | Safety gate uses the newest assessment; every stop is recorded | Fixed | 05 "The safety gate", 02, 03 |
| REL-2, SIM-2, SEC-3 | Critical | Exclusion lists in code, normalised names, "readable" defined | Fixed | 05 "Ingredient safety lists" |
| SIM-2 (part) | Critical | Replace the two ingredient tables with a data file | Later | Phase 4, when slicing C5 |
| SIM-1 | Critical | Goal "users finish patch test and check-in" does not fit the calendar | Owner | D-13; open question 23 |
| SEC-5 | High | Eye injury in the reaction chat and offline text | Fixed | Flow 5, 06, R-D1-01 |
| SEC-2 | High | Reaction red flag recorded on the server | Fixed | Flow 5, 05 |
| REL-3, SIM-8 | High | Exclusions have their own record and endpoint | Fixed | 03, 02 |
| REL-3, SIM-8, SEC-2 (part) | High | A reaction always excludes the product, without a tick | Owner | D-14 |
| SEC-4, REL-4 | High | Choose and start re-check safety; old results expire | Fixed | 02 "API", flow 4 |
| REL-5 | High | Partial ingredient lists rejected; hand check before a demo | Fixed | 05, 02 |
| REL-5 (part) | High | Hold products whose list changed sharply | Not adopted | A changed list goes through the same filters |
| REL-6 | High | Source failure is `FAILED`, never "no match" | Fixed | 06, 02 |
| REL-7 | High | Stuck searches: startup, errors, deadline | Fixed | 06 |
| COST-1, SEC-9 | High | AI call limits; spend limit in the Console | Fixed | 05, 06; **owner sets the Console limit** |
| COST-2 | High | Browser tests forced to fake AI and fake shop | Fixed | 02-containers |
| SIM-4 | High | Split slice 3 into smaller slices | Later | Phase 4 |
| SIM-4 (part) | High | Build check-in before C5 and D2 | Owner | D-16 |
| SIM-5, COST-5, REL-8 (part) | High | Run routine checks before the AI; remove the 3-try loop | Owner | D-15 |
| SIM-6 | High | Remove two of the three AI jobs | Not adopted | Part of the flowchart and D-07; first cut if the build runs late |
| SIM-7 | High | Every question, answer and skip result defined | Fixed | [03-inputs.md](../2-design/03-inputs.md) |
| REL-8 (part) | Medium | Overall deadline, `max_tokens` | Fixed | 06, 02 |
| REL-9 | Medium | Double clicks and two tabs | Fixed | 06 |
| REL-10 | Medium | Routine and check-in state changes | Fixed | 03, flows 5 and 6 |
| REL-11 | Medium | Migrations, health check, demo banner | Fixed | 02-containers |
| REL-12, SEC-6 | Medium | Keyword check without the AI; check-in red flags and 8-week stop | Fixed | 05, flows 3, 5, 6 |
| SEC-7 | Medium | Shop address and redirect check | Fixed | 05 |
| SEC-8 | Medium | Ports not open to the network | Fixed | 02-containers. HTTPS needed before anyone connects over a network |
| SEC-10 | Medium | AI wording cannot carry safety advice or links | Fixed | 05 |
| SEC-10 (part) | Medium | Block words such as "safe" in AI text | Not adopted | Word filters are unreliable; cautions come from code |
| COST-3, COST-4 | Medium | Output limits; reasons for the top 3 only | Fixed | 02 |
| COST-6 | Medium | Unused "concerns" output; reaction text check defined | Fixed | 02, 05 |
| COST-7 | Medium | C5 table starts at about 30, not 100 | Fixed | 03 |
| SIM-9 | Medium | Fill the catalogue only by `make seed` | Not adopted | Owner chose fetching on request (D-10); revisit if slice 3 runs late |
| SIM-10, COST-8 | Medium | Fewer test layers; a day budget per slice | Later | Phase 4 roadmap |
| SIM-11 | Medium | Check-in types and 30-day behaviour defined | Fixed | Flows, 03-inputs |
| SIM-11 (part) | Medium | Drop the 50+ band; drop the AI refusal fallback | Later | Question 13; slice 3 SDK check |
| SEC-11 | Low | No health data in error logs | Fixed | 05, 07 |
| SEC-12 | Low | Nothing stored until "save" is ticked | Fixed | 02, 03 |
| COST-9 | Low | Compare models at the end of slice 3 | Fixed | 07 |
| SIM-12 | Low | Documents disagreeing | Fixed | 04-open-questions, grilling notes, 13 |
| SIM-12 (part) | Low | C5 traffic-light colours | Later | Version 1 only highlights the user's allergens |

## Values chosen while fixing

These are new. Change any you disagree with.

- A "proceed" lasts 12 hours.
- AI calls: 30 per user per hour, 200 per day for the app. Overall search deadline 180 seconds.
- New rules R-EMG-04 (faint or confused) and R-DERM-07 (reaction to a product); both only make results more careful.
- "Taking isotretinoin now?" cannot be skipped.
- Without the AI, products are ordered by price.
- The C5 table starts at about 30 ingredients.

## Cost estimate

From the cost reviewer, based on assumed token counts, **not measured**: about $0.05 to $0.07 per search; about $36 in total for building tests, manual testing and 10 users on `claude-opus-5-5`; about $100 in a pessimistic case. This excludes the cost of the AI assistant that writes the code.

## Can it be finished?

The simplicity reviewer estimates slices 1 to 7 at 18 to 22 working days against about 14. This is a judgement, not a measurement, and the fixes above add some work. If the build runs late, cut in this order: slice 8; the two text AI jobs; live fetching; C5; D2. Never cut the safety gate, the exclusion lists or their tests.
