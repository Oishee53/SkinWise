# Feature D build plan (Phase 4 draft)

**Status: draft. No code and no tests are written until your "start coding".** The supervisor's written "go" was received (D-30). Needs feature A, slice 3a of feature B and slices 4a to 4c of feature C (D-25). Slice 6c also needs the AI adapter from slice 4d.

Slices 6 and 7 from the build order (D-18) are cut into five. The reaction report is built first with pick lists (no AI); the typed chat is added on top, so it can be cut without losing the safety behaviour.

| Slice | Gives the user | Journeys | Rough size (a guess) |
|---|---|---|---|
| [6a Patch test and start using](01-slice-6a-patch-test-and-start.md) | A patch-test tracker, a safety re-check at "start using", stop, check-in dates, and the test tool that moves dates forward | patch-test journey | 2 days |
| [6b Reaction report](02-slice-6b-reaction-report.md) | Report a reaction from any screen with pick lists; warning signs stop everything; reports can be corrected or deleted; the product is not suggested again | J9, J10 | 2.5 days |
| [6c Typed reaction chat](03-slice-6c-typed-reaction-chat.md) | Type what happened; the AI reads it into product and symptoms | J9, J10 typed | 2 days |
| [7a Check-in](04-slice-7a-check-in.md) | The follow-up check-in; one new product at a time | J11 | 1.5 days |
| [7b Alternative and the full loop](05-slice-7b-alternative-and-full-loop.md) | "Find another" after a stop or reaction; the whole loop on a test account | J16 | 1 day |

Order within this feature: 6a, 6b, 6c, 7a, 7b. **The overall build order (D-25) builds 6a, 6b, 7a, 7b right after slice 4c, and 6c later, after 4d.** See the [roadmap](../../08-implementation-roadmap.md). 6c and 7a share no data, so they can swap.

## Schedule

These sizes add about **9 days** of the 31.5. Days left and the cut order are in the [roadmap](../../08-implementation-roadmap.md). Cut first in this feature: 6c (typed chat), because 6b already gives the full safety behaviour with pick lists.

## Rules for every slice

Tests first with error cases first, everything in Docker, only the files listed, no commit or push by the AI, results in `../5-results/`, docs updated, report of folders touched and not touched. Tests never call the real AI.

## Choices I made (please check)

| Choice | What I chose | Why |
|---|---|---|
| **Moving the date forward** (D-13) | A test tool that **ages your own test data**: it moves the stored dates (patch test start, in-use date, check-in dates, safety answers) back by N days. The real clock is never faked. The tool exists only when `ENABLE_TEST_TOOLS=true` (off by default) and only touches the logged-in account | Every rule keeps using the real clock. Aging also makes the safety answers old, so after a jump you must answer the safety questions again, as a real user would |
| **When a check-in is due** | Counted from the day the user **started using** the product: basic products 10 days; targeted product by top goal: breakouts week 6 and week 12, dark marks week 8, anything else week 6 | The design says "day 10 after the patch test", which can mean two things (question 11) |
| **Deleting a report** | A mild report: the product can be suggested again (this is how you undo a mistake). A red-flag report: the product **stays excluded** | Careful default; to confirm with the reviewer and the privacy check |
| **Stopping a product by hand** | Asks "did it not suit you?"; yes excludes the product (reason: stopped), no does not | Matches the exclusion reasons in the domain model |
| **Which check-in answers unlock the next planned product** | "Working well" and "no change yet" after the first check-in; a stopped step also unlocks the next one (built in 5b) | A stopped step must not lock the plan |
| **Reaction advice text** | Fixed text from the AAD page: wash off, stop using, a cool compress or petroleum jelly may soothe, see a dermatologist if severe or not improving | Reviewer signs the wording |

## Waiting on others

- Reviewer: reaction advice wording, the warning keyword list (6c), R-DERM-05 (acne, 8 weeks), check-in timings (question 11).
- Supervisor: question 23 (no real users, the test tool) and the privacy check before any real user (health data saved without a tick).
- Before 6c: the Claude API key and spend limit from feature C.
