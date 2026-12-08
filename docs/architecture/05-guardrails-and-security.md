# 05 Guardrails and security

## Principles

1. Fixed code decides safety. The AI may explain, never decide.
2. Fail closed: if safety cannot be checked, no products are shown.
3. The AI may make a result more careful, never less careful.

## Rule list (draft, NOT medically signed off)

All rules live in one file, `backend/app/domain/safety_rules.py`, each with id, source and sign-off date. Open-question numbers refer to [04-open-questions.md](20-skinwise-mvp/1-discovery/04-open-questions.md).

### Stop rules

| Id | When | Outcome | Source | Signed |
|---|---|---|---|---|
| R-AGE-01 | Under 18 | Turned away (emergency line still shown) | Owner decision | |
| R-EMG-01 | Swelling of face, lips, mouth, tongue or throat | EMERGENCY | [NHS angioedema](https://www.nhs.uk/conditions/angioedema) | |
| R-EMG-02 | Trouble breathing | EMERGENCY | NHS angioedema | |
| R-EMG-03 | Eye injury or chemical in the eye | EMERGENCY | [NHS eye injuries](https://www.nhs.uk/conditions/eye-injuries/) | |
| R-EMG-04 | Feeling faint, dizzy, passing out or confused, with swelling or a skin infection | EMERGENCY | [nidirect angioedema](https://nidirect.gov.uk/conditions/angioedema), NHS cellulitis | |
| R-DERM-01 | Painful hot swelling, pus or fever | SEE_DERMATOLOGIST (urgent) | [NHS cellulitis](https://www.nhs.uk/conditions/cellulitis/) | |
| R-DERM-02 | Fast-spreading rash | SEE_DERMATOLOGIST (urgent) | [HSE cellulitis](https://www2.hse.ie/conditions/cellulitis/) | |
| R-DERM-03 | Mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks | SEE_DERMATOLOGIST | [NHS moles](https://www.nhs.uk/conditions/moles/) | |
| R-DERM-04 | Deep painful spots (cysts, nodules) | SEE_DERMATOLOGIST | [AAD acne](https://www.aad.org/public/diseases/acne/DIY/wont-clear) | |
| R-DERM-05 | No improvement after 8 weeks of treatment | SEE_DERMATOLOGIST | Flowchart; AAD expects some change in 4 to 6 weeks | |
| R-DERM-06 | Taking isotretinoin now | SEE_DERMATOLOGIST (prescriber) | Pharmacist to confirm | |
| R-DERM-07 | After a product: blisters, widespread redness, intense itching or severe pain | SEE_DERMATOLOGIST (urgent) | [AAD testing products](https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products); "severe pain" is a careful default | |

### Caution rules (exclude things, then proceed)

| Id | When | Effect | Source | Question |
|---|---|---|---|---|
| R-PREG-01 | Pregnant, breastfeeding, trying, **or skipped** | Exclude retinoids and hydroquinone; prefer mineral sunscreen | [AAD pregnancy](https://www.aad.org/public/everyday-care/skin-care-secrets/routine/pregnancy-skin-care) | 6 |
| R-PREG-02 | Same | Also exclude salicylic acid and benzoyl peroxide until a limit is set | Careful default | 7 |
| R-ISO-01 | Finished isotretinoin less than 12 months ago | Exclude exfoliating acids and retinoids | Sources say 6 to 12 months | 8 |
| R-RX-01 | Uses a prescribed skin product | No targeted actives; basics only; "ask your prescriber" | Careful default | 9 |
| R-PROC-01 | Skin procedure in the last 4 weeks | No targeted actives | **No source yet** | for reviewer |
| R-COND-01 | Eczema or rosacea | No acids or retinoids; exclude fragrance | **No source yet** | for reviewer |
| R-COND-02 | Any other known skin condition | No targeted actives | **No source yet** | for reviewer |
| R-ALG-01 | Ingredient on the user's avoid list | Exclude the product | User statement | |
| R-ING-01 | No readable ingredient list | Exclude the product | Flowchart C6 | |
| R-HIST-01 | The user earlier reported a reaction to this product | Show it only with a warning repeating their report; list it after unmarked products; never put it in a from-scratch routine. If the report was a red flag, exclude it | Owner decision D-14 | |

### Routine and use rules

| Id | Rule | Source |
|---|---|---|
| R-ONE-01 | One new product at a time | Flowchart; AAD warns frequent switching can worsen acne |
| R-PATCH-01 | Patch test twice a day for 7 to 10 days on a coin-sized spot (inner arm or elbow) before face use | [AAD testing products](https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products) |
| R-D1-01 | Check-in starts with the red-flag question. The reaction chat opens straight to typing, with the warning signs listed above the box, each tappable. Both are built from the same rule file as A2; a yes or a tapped sign ends the chat. **Differs from the flowchart** for the chat (D-22) | Flowchart; owner decision D-22; rules R-EMG and R-DERM |

### Routine compatibility rules (draft)

"Strong active" means a retinoid, exfoliating acid, salicylic acid or benzoyl peroxide. A **block** means SkinWise never suggests such a combination; a **warning** is shown to the user.

| Id | Rule | Effect | Source |
|---|---|---|---|
| R-CLASH-01 | Retinoid and an exfoliating or salicylic acid in the same routine | Block | **No source yet** |
| R-CLASH-02 | Vitamin C with a retinoid | Allowed only as vitamin C in the morning and retinoid in the evening | Flowchart C6 |
| R-CLASH-03 | Benzoyl peroxide and a retinoid at the same time of day | Block | **No source yet** |
| R-LOAD-01 | More than one strong active at the same time of day | Block | **No source yet** |
| R-BAL-01 | A drying cleanser or targeted product (salicylic acid, benzoyl peroxide, strong sulfates) | The routine must include a moisturiser; a cleanser without these is preferred next to a drying targeted product | **No source yet** |
| R-SUN-01 | Retinoid or acid | A morning sunscreen must be in the routine, started before the active | **Source to add** |
| R-UNK-01 | A current product has no readable ingredient list | Say the check is incomplete; add no strong active | Careful default |

Problems in the user's **current** routine are shown as warnings with the reason; SkinWise does not change anything on its own. If a block rule is broken, the screen offers "Start from scratch".

A rule marked "no source yet" stays in the prototype only and must be sourced or removed before real users.

## Ingredient safety lists

Exclusion rules never depend on the C5 explanation table. Their names and synonyms are constants in `backend/app/domain/ingredient_lists.py`, with a source and sign-off like the rules, so they cannot be empty or unloaded.

- Lists: retinoids, hydroquinone, exfoliating acids, salicylic acid (including its common salts and willow bark), benzoyl peroxide, vitamin C and its derivatives, drying cleansing agents, fragrance (the words "fragrance" and "parfum" plus the named EU allergens).
- The user's own pasted ingredient lists are matched against the same lists.
- Label names are normalised before matching: case, spacing, percentages, bracketed alternatives such as "Aqua (Water)". Commas inside a name ("1,2-Hexanediol") do not split it.
- "No targeted actives" means: no `TARGETED` category, and no ingredient from the retinoid, acid, hydroquinone or benzoyl peroxide lists. "Basics only" means cleanser, moisturiser and sunscreen that pass this.
- A list is **readable** only if it comes from the page's labelled full-ingredient section, there is exactly one such section, it has at least 5 names and no "..." or "etc.". Otherwise R-ING-01 excludes the product.
- Known limit: a name missing from a list is not caught. The reviewer signs the lists as well as the rules.

## The safety gate

- A search, a product choice and "start using" are allowed only when the user's **newest** assessment (across all sessions) is PROCEED or PROCEED_WITH_CAUTION, was made in this login session, is under 12 hours old and uses the current rules version.
- **Every stop is recorded**, whether it comes from A2, the reaction chat, check-in or the free-text safety question. It is saved as an assessment (rule ids only), so it overrides any earlier "proceed".
- Warning-sign fields have no default. A missing field is an error, never "no". A partial submission can produce a stop, never a proceed.
- The stop screen shows even if saving the stop fails.

## How the safety questions work

- The full question list, what each answer does and what "skip" does: [03-inputs.md](20-skinwise-mvp/2-design/03-inputs.md).
- Asked on every visit, pre-filled from last time, with an "is there anything new?" button.
- **Current warning signs are never pre-filled.** The user answers them fresh each time (D-08).
- After 30 days the user is asked to go through every question again (answers pre-filled).
- Skipping a question gives the careful result (D-09). Warning signs cannot be skipped.
- Emergency and dermatologist results end the journey. Re-answering the questions is the only way back.

## AI guardrails

| Risk | Guardrail |
|---|---|
| AI recommends an unsafe product | It only sees products that passed the code filters; unknown ids are rejected |
| Instructions hidden in a product page or user text | Passed as data in a separate field; no tools are given to the model; output must fit a schema |
| Typed text mentions a warning sign | A code keyword list runs on the reaction message and the check-in text box. On the reaction message the AI also looks. Either one makes the app ask the explicit yes/no safety question once for that text; neither can clear a flag. The keyword check works when the AI is down. Check-in text does not go to the AI |
| AI misreads a reaction message | Output is limited to fixed sets and to ids of the user's own routine items; the app shows what it recorded, with Change and Delete; unclear means the user picks |
| User types instructions into the reaction chat | The only possible output is a reaction record. The AI cannot change the profile, allergies, safety answers or results, and writes nothing the user sees |
| AI sounds like a doctor | Results are labelled "AI explanation" and "not a diagnosis"; the prompt asks for short reasons and code trims them |
| AI text contradicts safety advice | Patch test and safety cautions are written by code. AI text containing a link is dropped. The search jobs send only length-capped names and ingredient tokens in a checked format |
| AI fails or refuses | Labelled non-AI result; see 06 |

## Security

| Area | Rule |
|---|---|
| Passwords | argon2 hash; minimum 10 characters |
| Sessions | Random token in an `HttpOnly`, `SameSite=Lax` cookie; only its hash is stored; 7-day expiry |
| Cross-site requests | Same origin through the web proxy; state-changing requests require a JSON content type and an origin check |
| Access | Every query is filtered by the logged-in user; tests try to read another user's data |
| Login abuse | Limit failed attempts per account |
| Input | Pydantic validation; free text capped at 500 characters |
| Rendering | React escaping; no raw HTML from scraped or AI text |
| Outbound fetches | `https` to exactly `skinnora.com` or `www.skinnora.com`, no credentials or other port; every redirect hop is checked; 2 MB and 10 seconds at most; no user-supplied URLs. The same check applies before a link is stored or shown |
| AI spend | Per user 30 AI calls an hour; `AI_DAILY_CALL_LIMIT` for the whole app (default 200); `max_tokens` per job; a spend limit set by the owner in the Claude Console |
| Network | The web port is bound to `127.0.0.1`; the API port is not published |
| Error logs | SQL parameters hidden; database and validation errors log type and place only; rejected input is not echoed; AI SDK debug logging off |
| Secrets | `.env` only, never committed; no keys in images or logs |
| Containers | Non-root user; pinned image versions |

## Privacy (prototype)

- Test data only. No real users until the legal questions (19, 20) are answered.
- Safety answers stay in our database and are not sent to the AI.
- Skin details, goals, climate and ingredient names **are** sent to the AI.
- The typed reaction message and the names of the user's routine products **are also** sent to the AI (D-22). The message is health data and may contain anything the user writes; the screen says so before sending. No other typed text is sent.
- No health data in logs. Users can delete their account and all data.
- Reporting a reaction saves it: there is no separate "save" button (D-14). The screen says so **before** the user sends it, and every report can be deleted. Deleting a report also removes its warning. Check-in details are saved the same way.
- The user's current routine is stored and can be deleted.
- Ingredient risk notes are information with a source, not a safety score. EWG-style scores never decide what is excluded.
