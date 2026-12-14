# 03 Grilling notes

Status: DONE. 4 rounds answered; no changes requested to the shared understanding.

## Round 1 (answered 2026-12-07)

| # | Question | Answer | Effect on the design |
|---|---|---|---|
| Q1 | Who is version 1 for? | **Adults 18+ only.** Teen mode later. | A5 becomes a simple turn-away for under 18 ("ask a parent or see a doctor"). Flow-trace gaps 4 and 5 (teen questions, parent consent) are out of version 1. Age bands under 18 need no sign-off yet. |
| Q2 | Who signs off safety rules, and what happens after "see a dermatologist"? | Owner's answer: **do not design what the user does after a "see a dermatologist" result.** The app's knowledge is limited; sensitive cases go to a dermatologist or expert. | A3 outcomes 1 and 2 (emergency, dermatologist) are **end points**: show the reason and stop. A4 does not need the "I saw a doctor, add their advice" loop. The sign-off question (who names the reviewer) is still open for the supervisor. |
| Q3 | Health data to a non-Bangladesh LLM? | **Yes, minimum data only.** Provider decided after the legal answer. | One LLM module; send only what each call needs; no name, email or photos. |
| Q4 | Where do products come from? | **Scrape the web for live prices. Ingredient lists from a reliable site, e.g. SkincareBD.** (Replaces the proposal of a hand-checked database.) | New risks, see "Risks from Q4" below. |
| Q5 | Which screens are in version 1? | **Yes** to the proposal. In: A1 to A4, B1, C1, C2, C2*, C5, D1, D2, E. Later: C3, standalone C6 screen, label photo, A5 teen mode. | Slice planning (Phase 4) starts from this list. C6 checks still run inside B1. |
| Q6 | Platform, language, accounts? | **Yes.** Web app that works on phones, English first (Bangla later, text kept in one place), login required, in-app reminders only. | |

## Round 2 (answered 2026-12-07)

| # | Question | Answer | Effect on the design |
|---|---|---|---|
| Q7 | SkincareBD scraping allowed? Fallback? | **Yes.** Fallback: hand-entered list of about 30 products if scraping is not allowed or cannot be confirmed. **Action for the owner:** open robots.txt and the terms page in a browser and confirm. | With the December deadline the hand-entered list is the likely version 1 source; scraping becomes a later improvement. |
| Q8 | Price freshness | **Yes.** Prices refreshed on a schedule (about daily), always shown with "as of" date; ingredient lists re-checked weekly; product hidden if its list changed or disappeared. | Needs a scheduled job (later slice). With a hand-entered list: each product row has a "last verified" date. |
| Q9 | Where the journey ends | **Yes.** Emergency and dermatologist results are end points: reason, "what to bring" list, emergency number (replaced by a hospital instruction, D-31), no products, no loop. Only way back is re-answering A2 later. | A4 simplified. |
| Q10 | Safety rule storage | **Yes.** One versioned rules file; each rule has a source link and sign-off date; changed only by reviewed commit; AI cannot change or override. | |
| Q11 | Success criteria | **Yes.** (a) every red-flag test case stops at an emergency or dermatologist screen; (b) no product shown with a missing ingredient list; (c) no recommendation contains a user-listed allergen; (d) 5 to 10 test users finish find, patch test, check-in without a safety error. | Becomes the testing strategy core (Phase 2). |
| Q12 | Project type and deadline | **Deadline: within this December (2026).** Project type and team size not stated yet. | **Biggest scope driver.** About 3.5 weeks left from 7 Dec. Version 1 must be sliced so it can stop at any point with something working. |
| Q13 | Unclear A1 text; returning users | **Yes** to buttons when path is unclear, with a change: **safety questions are asked on every visit** (A2), plus an **"is there anything new?" button** even after updating them. Within 30 days the app **reminds the user to update from scratch, with previous answers pre-filled and editable.** | Replaces the "nothing changed skips the questions" idea in A1*. Needs: saved answers with a date, pre-fill, reminder. |

## Round 3 (answered 2026-12-07)

| # | Question | Answer | Effect on the design |
|---|---|---|---|
| Q14 | Who builds, what is due? | **Owner is building alone, and the AI assistant writes the code.** Deadline end of December 2026. Deliverable beyond the working app (report, slides) not stated. | The owner still runs Docker, reviews the diff, commits, and talks to the supervisor. The AI asks before each coding phase (project rules). |
| Q15 | Slice order, stop at the deadline | **Yes.** Slice 1 Docker skeleton; 2 A1 to A3 + A4 stop; 3 B1 + C1 on hand-entered products; 4 C5; 5 C2* + D1; 6 D2; 7 E; 8 full C2 routine plan only if time is left. | Whatever is finished and tested on 31 Dec is version 1. |
| Q16 | Schedule | **Yes.** Phase 1 by 9 Dec; Phases 2 and 3 by 12 Dec (supervisor "go"); Phases 4 and 5 by 14 Dec; build 15 to 28 Dec; E2E, docs and report 29 to 31 Dec. | Planning docs stay thin. |
| Q17 | LLM now? | **Yes.** Claude API for the prototype; all calls in one module; privacy settled before any real user data. | Prototype uses test data only (Q2). |
| Q18 | Stack | **Yes.** Python (FastAPI) backend; simple web frontend (React or plain HTML and JavaScript), final choice in Phase 2. | |

## Round 4 (answered 2026-12-07)

| # | Question | Answer | Effect on the design |
|---|---|---|---|
| Q19 | Where does product data come from? | **Scrape when the user asks, with a cache.** The owner states SkincareBD and Skinnora are reliable. Replaces the hand-collected list (Q19 proposal) and the scheduled refresh in Q8. | See "Product data after Q19". |
| Q20 | Login | **Yes.** Email and password, hashed; no email verification or reset. | |
| Q21 | Report | **Yes.** Playbook docs are the source; short report assembled in the last 3 days. | |

## Scope change (owner, 2026-12-08)

The owner's overview, in short:

- Korean and Japanese skincare products, scraped from the web.
- Recommendations need the full picture: skin type and condition (oily, dry, combination, acne-prone, dehydrated), climate, goal, current routine, allergies, pregnancy safety.
- The whole routine must work together: compatibility, balance (a drying product offset by a hydrating one), sunscreen when an ingredient raises sun sensitivity.
- Tell the user about ingredient risks; show the full ingredient list and what each ingredient does.
- Feedback after some time, then an alternative product or plan.
- Possibly parallel agents.
- Two buttons: replace a product in an existing routine, or suggest a whole routine from scratch.

Accepted cuts: free-text requests, AI guess at a reaction's cause, Japanese products until a shop is found. Design effects: D-17 to D-21.

Source check, 2026-12-08: EWG's Skin Deep page and CosDNA refused automated reading (HTTP 403); incidecoder.com redirected to `inkeedecoder.com`, which was not followed; none of their terms were read. Skinnora's home page listed many Korean brands and one Japanese-looking product (hair care); its full catalogue was not checked.

## Product data after Q19

Checked 2026-12-07:

- **Skinnora** (skinnora.com): three product pages each showed price in BDT, stock status and a full ingredient list (plain comma-separated text). robots.txt does not disallow `/product/` or `/shop/` for general agents, but disallows named AI crawlers and states `ai-train=no`. A product sitemap exists. No public API found (not probed). **Terms section 6 and 8 forbid copying or using content without permission.**
- **SkincareBD** (skincarebd.com): every automated request returned HTTP 403. Not usable by a scraper unless the site gives permission or a feed. We do not work around the block.

Proposed design (to confirm in Phase 2):

- Skinnora is the version 1 source. SkincareBD only if it grants access.
- A product index from the sitemap (superseded in Phase 2: category pages are used, see 02-system-architecture); product details fetched on demand and cached: price and stock about 24 hours, ingredient list about 7 days. Shown with "as of" time.
- Polite fetching: honest user agent, low rate, only the pages needed, obey robots.txt.
- Missing or unreadable ingredient list: "cannot be checked", never recommended (unchanged).
- Tests never hit the live site; they use a few saved sample records.
- **Permission:** the owner states (2026-12-07) that they have permission from Skinnora. Keep the written proof (message or email) in case the supervisor asks. SkinWise links to the product page and does not copy descriptions or images unless the permission covers them.

## Shared understanding (to be confirmed by the owner)

1. SkinWise helps adults (18+) in Bangladesh with mild skin concerns; under 18 are turned away. Not a diagnosis tool.
2. Fixed rules decide safety. Emergency and "see a dermatologist" results end the journey.
3. Safety questions are asked every visit, with an "anything new?" button; a 30-day reminder offers a full update with answers pre-filled.
4. Version 1 slices, in order: Docker skeleton; A1 to A4; B1 + C1; C5; C2* + D1; D2; E; C2 if time. Deadline 31 December 2026.
5. Web app, mobile friendly, English, email and password login, in-app reminders.
6. Python (FastAPI) backend; simple web frontend; Claude API behind one module; test data only until privacy is settled.
7. Products fetched on demand from Skinnora with a cache; no product without a checkable ingredient list.
8. Owner builds alone with the AI writing code; owner runs, reviews, commits and gets approvals.

## Risks from Q4 (to settle in round 2 and Phase 3)

- **SkincareBD could not be read by an automated fetch.** All requests (robots.txt, home page, sitemap, products.json) returned HTTP 403. So we do not yet know: its robots.txt rules, whether pages show full ingredient lists, its terms of use on scraping, or whether it has an API or product feed. A person must open `https://www.skincarebd.com/robots.txt` and the terms page in a normal browser.
- Scraping a site that blocks automated access may breach its terms. Permission from the site owner, or an official feed, may be needed.
- One source for ingredients is a single point of failure (site changes layout, goes down, or the list is wrong).
- Safety rule already agreed: if the ingredient list is missing or cannot be read, the product is shown as "cannot be checked" and never recommended.

## Open from before the grilling

- Who is the named dermatologist or pharmacist who signs the rule list (Q2, second half)? Goes to the supervisor.
- Real-person question (who is the first user) not answered; optional.
