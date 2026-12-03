# 02 Flow trace

Status: DRAFT. Traced from the SkinWise flowchart (lanes A to E). Check names and wording against the original.

Each screen lists what the user gives (input), what they see (output), who decides, and where it goes next.

**Who decides:**
- **RULES**: fixed, tested safety code. Same answer every time. The AI cannot override it.
- **AI**: the agent (search, ranking, explaining, best guesses).
- **USER**: the user's own choice.

---

## Journeys

**New user, adult:**
A1 Profile -> A2 Safety questions -> A3 Safety gate -> B1 AI search -> C1 / C2 / C3 (by chosen path) -> C2* Patch test -> daily use -> E Check-in -> next routine step

**New user, under 18:**
A1 -> A5 Age rules -> under 13: stop (see a doctor) | 13 to 17: teen mode -> A2 -> A3 -> B1 (teen limits)

**Returning user:**
A1* Welcome back -> "Nothing changed" -> B1 / C screens | "Something changed" -> A2 -> A3

**Red flag found:**
A2 / D1 / E -> A3 rule -> Emergency message (stop) or A4 See a dermatologist (products paused)

**Reaction:**
any screen ("Having a reaction?") -> D1 Reaction chat -> red flag: stop | otherwise D2 What we found -> B1 alternatives, or A4 if not settling

**Follow-up:**
weeks after a start -> E Check-in -> working: next step | no change: wait | reaction: D1 | stopped: exclude, B1

---

## Lane A: Start and safety

### A1* Returning user
- **Opens when:** a returning user opens the app.
- **Input:** ticks what changed since last visit: new medicine, pregnancy (or trying, breastfeeding), new product or reaction, new symptom or warning sign.
- **Output:** "Welcome back, anything changed since <date>?"
- **Decides:** USER answers; RULES force a safety re-check if anything changed (medicines and pregnancy can change).
- **Next:** nothing changed -> continue | something changed -> A2.

### A1 Profile
- **Opens when:** a new user starts.
- **Input:** free text ("my cleanser leaves my skin tight"); path: find / replace / build / review; age band; skin type (2 quick questions if unsure); top goal + 2 concerns; allergies; budget and place (BDT, Bangladesh humid); current routine (name or label photo).
- **Output:** a form where fields appear only when they matter for the request.
- **Decides:** USER fills it; AI reads the free text and picks which fields to show.
- **Stored:** age band only, never a birth date.
- **Next:** under 18 -> A5 | otherwise -> A2.

### A2 Safety questions
- **Input:** pregnancy / breastfeeding / trying (18+ only); prescribed skin products; isotretinoin taken and when finished; procedures in last 4 weeks (peel, laser, injections, waxing); known skin conditions; marks that stay dark for months; warning signs right now (face or lip swelling, trouble breathing, pain, pus, fever, fast-spreading rash, changing mole or sore that won't heal).
- **Output:** questions with "skip" allowed, and "why we ask".
- **Decides:** USER answers; nothing decided here yet.
- **Next:** A3.

### A3 Safety gate
- **Input:** answers from A1 and A2.
- **Output:** one of five outcomes:
  1. **Emergency**: face or lip swelling, trouble breathing, eye injury -> "get emergency help now", no products.
  2. **See a dermatologist**: severe or painful acne, pus or fever, fast-spreading rash, changing mole, prescription conflict, no progress -> products paused (A4).
  3. **Proceed with cautions**: pregnancy, sensitive skin, known conditions -> unsafe ingredients excluded; AI explains why and offers alternatives.
  4. **Age rules** (A5): under 13 none; 13 to 17 simple routine; 18+ full; 50+ gentler picks.
  5. **Proceed**: no flags -> B1.
- **Decides:** **RULES only** ("fixed safety rules decide this, not the chatbot's opinion"). If information is missing, AI asks more or says it cannot recommend with confidence.
- **Open:** red flags, age bands and isotretinoin timing to be set by a dermatologist or pharmacist.
- **Next:** emergency: stop | dermatologist: A4 | proceed: B1.

### A4 See a dermatologist
- **Input:** none (shown by A3, D2 or E).
- **Output:** "we are not recommending products now"; why (from the user's answers); what to bring to the visit; emergency reminder; "save summary for my visit"; "I saw a doctor, add their advice".
- **Decides:** RULES chose this screen; AI may write the summary from the user's answers.
- **Next:** user adds the doctor's advice -> A2 again.

### A5 Age rules
- **Input:** age band from A1; parent/guardian tick for teens.
- **Output:** under 13: no products, see a paediatrician | 13 to 17: teen mode (gentle cleanser, moisturiser, sunscreen; no strong actives or exfoliating acids unless a doctor says so; acne or eczema -> doctor) | 18+: full | 50+: gentler, more hydrating first.
- **Decides:** **RULES only.** Bands are placeholders until a paediatric dermatologist sets them.
- **Next:** 13 to 17 -> A2 (teen mode) | under 13 -> stop.

---

## Lane B/C: AI works, then results

### B1 AI searches and checks
- **Input:** profile + safety result (no user action, "nothing to do on your side").
- **Output:** live progress of the agent steps:
  1. Read profile and safety rules.
  2. Search websites and database (Bangladeshi shops, brand sites).
  3. Apply hard filters: allergens, budget, origin, stock. (RULES)
  4. Check ingredients: remove unsafe or unknown. (RULES, explained in C5)
  5. Check reviews and the user's own reaction history. (AI)
  6. Rank and build the routine, one product at a time. (AI)
  7. Check routine fit: conflicts, balance, sun. (RULES + AI, see C6)
- **Pass:** explain and show result. **Fail:** swap or reschedule the product, back to step 6, max 3 tries. After 3 fails the AI stops and asks the user to relax a limit, or suggests a doctor.
- **Decides:** AI searches and ranks; RULES filter and check. Only approved websites are searched; new sites go to review first.
- **Next:** C1, C2 or C3 depending on the path chosen in A1.

### C1 Find or replace one product
- **Input:** user's complaint, e.g. "skin feels tight after washing".
- **Output:** best match + 2 alternatives: name, brand and origin, price, "ingredients verified", why it fits, caution (patch test), expected time to judge, reviews ("reports, not proof"). Buttons: Ingredients (C5), Fit check (C6), Source, Choose, Exclude, Reaction (D1).
- **Decides:** AI picks and explains; USER chooses.
- **Next:** Choose -> C2* patch test.

### C2 Build a routine, one by one
- **Output:** a stepped plan. Only step 1 today; each next step unlocks after a check-in:
  1. Cleanser (now) - patch test 7 to 10 days, then daily.
  2. Moisturiser (later).
  3. Sunscreen every morning (later).
  4. One targeted product for the top goal (later, judge after 6+ weeks).
  5. More only if still needed (optional), one at a time.
  Also shows what was left out and why (toner, eye cream, face oil, second serum).
- **Decides:** RULES fix the order and "one new product at a time"; AI picks the products.
- **Note:** patch test and timing come from AAD guidance via an article; to be verified from the primary source.
- **Next:** Start step 1 -> C2*.

### C2* Patch test and start
- **Output:** patch test steps (inner arm or elbow, twice a day for 7 to 10 days; wash-off products about 5 minutes), a 10-day tracker, in-app reminders.
- **Input:** "No reaction, start using it" or "I had a reaction".
- **Decides:** RULES (fixed steps and durations); USER reports the result.
- **Next:** no reaction -> daily use, check-in later (E) | reaction -> D1.

### C3 Review my routine
- **Input:** the user's current products.
- **Output:** one label per product: KEEP / REDUCE / SWAP / STOP, with a reason; simplest version of the routine; gaps (e.g. no sunscreen). Buttons: fix first one (C1), keep my routine, reaction (D1).
- **Decides:** RULES for allergen and conflict hits (SWAP, STOP); AI for overlap and judgement (REDUCE) and explanations; USER decides what to change.
- **Next:** fix first flagged product -> C1.

### C5 Ingredients explained
- **Opens from:** C1 or C2 buttons, or B1 step 4.
- **Output:** each ingredient with a traffic-light colour, what it does, and a note; the user's allergens highlighted; "label order is a rough guide to amount, exact % unknown"; sources and "last verified" date.
- **Decides:** RULES for the allergen match (red); AI explains from cited sources only.
- **Next:** back to the result screen.

### C6 Routine check
- **Opens from:** C1, C2 or C3 buttons, or B1 step 7.
- **Output:** irritation load of the whole routine; timing (e.g. vitamin C morning, retinoid evening every other night, each rule with its source); balance (drying cleanser -> gentler cleanser first); sun (exfoliating acid -> sunscreen required); "not recommended for you" with reasons (allergen, user reports + related condition, no full ingredient list).
- **Decides:** RULES for timing, sun, allergen and "no ingredient list" checks; AI for balance and explanation.
- **Next:** back to the result screen. If a check fails, AI swaps or reschedules and re-checks.

---

## Lane D: After you start

### D1 Reaction chat (any time)
- **Input:** the user's message ("I got irritation after the moisturiser"); safety question answer; which products started or changed in the last 2 weeks; symptoms (stinging, redness, itching, burning, dryness, breakouts); timing (minutes, hours, days); location, strength 1 to 5, eased after washing?
- **Output:** chat with buttons.
- **Decides:** **RULES** ask the red-flag question first. Yes -> "stop all new products, get medical or emergency help", chat stops. AI asks the follow-up questions and listens.
- **Next:** red flag -> stop | otherwise -> D2.

### D2 What we found
- **Output:** most likely cause, also possible, less likely (with reasons from products, timing, symptoms); "a best guess, not a diagnosis"; what to do now (stop suspect, keep a basic routine, re-add one at a time with patch test).
- **Input:** show gentler alternatives; exclude this product; avoid an ingredient (suspected, unconfirmed); save to reaction history (deletable); "getting worse" -> doctor.
- **Decides:** AI makes the best guess; RULES fix the "what to do now" steps and the doctor route; USER chooses what to save or exclude.
- **Next:** alternatives -> B1 | not settling -> A4 | exclude -> saved to profile.

### D3
- Listed in the lane title (D1 to D3) but no D3 screen in the flowchart. See gaps.

---

## Lane E: Follow-up check-in

### E Check-in
- **Opens when:** some time after a product starts (days for a cleanser, several weeks for actives).
- **Input:** working well / no change yet / irritation or reaction / I stopped; what happened (dryness, stinging, redness, breakouts, itching, other); started after how many days; times used per week; save to improve future picks (deletable).
- **Output:** "You started <product> N weeks ago, how is it going?"; red-flag reminder.
- **Decides:** RULES for check-in timing and the red-flag route; USER answers.
- **Next:** working -> next routine step (or done) | no change -> keep going, check later | reaction -> D1 | stopped -> exclude, find alternative (B1).

---

## Who decides what (summary)

| Decided by | Screens and checks |
|---|---|
| **RULES** | A3 safety gate, A5 age rules, red-flag questions (A2, D1, E), hard filters (allergen, budget, stock), unsafe or unknown ingredients, one new product at a time, patch test steps, check-in timing, sunscreen required with acids, max 3 retries |
| **AI** | Reading free text, which fields to show, web search, ranking, explanations (C1, C5, C6), review summaries, D2 best-guess cause, doctor visit summary |
| **USER** | All answers, choosing a product, start after patch test, keep or change routine, exclude, save or delete history |
| **RULES + AI** | B1 step 7 / C6 routine fit, C3 labels: rules flag hard problems, AI judges the rest and explains |

Design point for Phase 2: everything in the RULES row must be deterministic, tested code, not a prompt.

---

## Gaps found while tracing (for open questions)

1. **D3 is missing.** The lane says D1 to D3, but only D1 and D2 exist. Is D3 planned (for example a reaction history screen)?
2. **C4 is referenced but missing.** B1 says "results C1, C2 or C4". Is that meant to be C3 (review my routine)?
3. **Where "Nothing changed" goes.** A1* continue -> straight to B1, or back to the last result screen?
4. **Teen mode with A2.** Pregnancy question is 18+ only. Which other A2 questions does a teen see?
5. **Parent/guardian tick.** Is a tick enough, or is real consent needed?
6. **B1 finds nothing.** What does the user see if the search returns zero products before the 3 tries?
7. **"Not enough information" in A3.** How many follow-up questions before the AI says it cannot recommend?
8. **Reminders.** "Remind me twice a day (in the app)" and check-ins: in-app only, or push / email?
9. **Label photo (A1).** Is reading a label photo in version 1?
10. **Approved websites.** Who approves a new source in B1, and how?
