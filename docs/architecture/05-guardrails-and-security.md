# 05 Guardrails and security

## Principles

1. Fixed code decides safety. The AI may explain, never decide.
2. Fail closed: if safety cannot be checked, no products are shown.
3. The AI may make a result more careful, never less careful.

## Rule list (draft, NOT medically signed off)

All rules live in one file, `backend/app/domain/safety_rules.py`, each with id, source and sign-off date. Sources are discussed in [09-safety-sources.md](09-safety-sources.md) (S-numbers below point to its register). "Partly" means a source backs the idea but not the exact number or scope. Open-question numbers refer to [04-open-questions.md](20-skinwise-mvp/1-discovery/04-open-questions.md).

### Stop rules

**Emergency screen text (D-31):** "Go to the nearest hospital emergency department now. Do not wait." No phone number is shown anywhere in the app. The same instruction is used wherever an emergency line is mentioned.

| Id | When | Outcome | Source | Signed |
|---|---|---|---|---|
| R-AGE-01 | Under 18 | Turned away (the hospital emergency instruction is still shown) | Owner decision: product scope. Partly: [AAD tweens and teens](https://www.aad.org/news/dermatologist-guide-skincare) | |
| R-EMG-01 | Swelling of face, lips, mouth, tongue or throat, a tight throat, or trouble swallowing | EMERGENCY | [NHS angioedema](https://www.nhs.uk/conditions/angioedema/), [NHS anaphylaxis](https://www.nhs.uk/conditions/anaphylaxis/) | |
| R-EMG-02 | Trouble breathing, or blue, grey or pale lips or skin | EMERGENCY | [NHS anaphylaxis](https://www.nhs.uk/conditions/anaphylaxis/) | |
| R-EMG-03 | Eye injury or chemical in the eye | EMERGENCY | [NHS eye injuries](https://www.nhs.uk/conditions/eye-injuries/) | |
| R-EMG-04 | Feeling faint, dizzy, passing out or confused, with swelling or a skin infection | EMERGENCY | [nidirect angioedema](https://www.nidirect.gov.uk/conditions/angioedema), [NHS cellulitis](https://www.nhs.uk/conditions/cellulitis/) | |
| R-EMG-05 | A spreading rash with blisters or peeling skin, or with sores in the mouth or eyes | EMERGENCY | [NHS Stevens-Johnson syndrome](https://www.nhs.uk/conditions/stevens-johnson-syndrome/) | |
| R-EMG-06 | A rash that does not fade when pressed | EMERGENCY | [NHS sepsis](https://www.nhs.uk/conditions/sepsis/) | |
| R-EMG-07 | Painful hot swollen skin or pus, together with a very high temperature or shivering | EMERGENCY | [NHS cellulitis](https://www.nhs.uk/conditions/cellulitis/) | |
| R-DERM-01 | Painful hot swelling, pus, golden crusted sores, or fever | SEE_DERMATOLOGIST (urgent) | [NHS cellulitis](https://www.nhs.uk/conditions/cellulitis/), [NHS impetigo](https://www.nhs.uk/conditions/impetigo/) (partly) | |
| R-DERM-02 | Fast-spreading rash | SEE_DERMATOLOGIST (urgent) | Partly: [NHS Stevens-Johnson syndrome](https://www.nhs.uk/conditions/stevens-johnson-syndrome/). The earlier HSE page could not be read | |
| R-DERM-03 | Mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks | SEE_DERMATOLOGIST | [NHS moles](https://www.nhs.uk/conditions/moles/) | |
| R-DERM-04 | Deep painful spots (cysts, nodules) | SEE_DERMATOLOGIST | [AAD acne](https://www.aad.org/public/diseases/acne/DIY/wont-clear), [NHS acne](https://www.nhs.uk/conditions/acne/) | |
| R-DERM-05 | **Acne** not better after 8 weeks of treatment. Never used for dark marks or other goals | SEE_DERMATOLOGIST | Partly: [AAD](https://www.aad.org/public/diseases/acne/DIY/wont-clear) expects some change in 4 to 6 weeks; [NHS](https://www.nhs.uk/medicines/benzoyl-peroxide/) allows 12. 8 weeks is a careful default | |
| R-DERM-06 | Taking isotretinoin now **and** pregnant, breastfeeding, trying, or that question skipped (D-46) | SEE_DERMATOLOGIST (prescriber) | [NHS isotretinoin](https://www.nhs.uk/medicines/isotretinoin-roaccutane/) | |
| R-DERM-07 | After a product: blisters where it was applied, widespread redness, intense itching or severe pain | SEE_DERMATOLOGIST (urgent) | Partly: [AAD testing products](https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products) (severe or unrelieved reaction), [FDA acne rules](https://www.ecfr.gov/api/renderer/v1/content/enhanced/current/title-21?part=333&subpart=D) (irritation). The list of signs is a careful default | |
| R-DERM-08 | Known condition is perioral dermatitis (rash around the mouth, nose or eyes) | SEE_DERMATOLOGIST ("see a doctor or pharmacist"; no products) | [PCDS leaflet](https://www.pcds.org.uk/patient-info-leaflets/perioral-dermatitis), [BAD leaflet](https://www.skinhealthinfo.org.uk/condition/peri-oral-dermatitis) | |

### Caution rules (exclude things, then proceed)

| Id | When | Effect | Source | Question |
|---|---|---|---|---|
| R-PREG-01 | Pregnant, breastfeeding, trying, **or skipped** | Exclude retinoids and hydroquinone; prefer mineral sunscreen | [AAD pregnancy](https://www.aad.org/public/everyday-care/skin-care-secrets/routine/pregnancy-skin-care) | 6 |
| R-PREG-02 | Same | Also exclude salicylic acid, benzoyl peroxide and exfoliating (AHA) acids, whatever the strength, because labels often do not state it | Careful default, stricter than [NHS](https://www.nhs.uk/medicines/benzoyl-peroxide/) and the articles in [09](09-safety-sources.md), which allow low strengths | 7 |
| R-PREG-03 | Same | Also exclude the **pregnancy avoid** list: oxybenzone, octinoxate, homosalate, avobenzone; rosemary, sage, clary sage, jasmine and juniper oils; bakuchiol | Careful default from shop and blog articles ([09](09-safety-sources.md), S-53 to S-57), not from a health body | |
| R-PREG-04 | Same | Excludes nothing. Lists products with a **pregnancy preferred** ingredient first (azelaic acid, niacinamide, vitamin C, hyaluronic acid) and adds the fixed text "Ask your doctor before using a new product if you are pregnant, breastfeeding or trying" | Azelaic acid: [review](https://pmc.ncbi.nlm.nih.gov/articles/PMC9823189/); the others: shop and blog articles | |
| R-ISO-01 | Finished isotretinoin less than 12 months ago | Exclude exfoliating acids and retinoids | Partly: [JAMA Dermatology review](https://jamanetwork.com/journals/jamadermatology/fullarticle/2632046) discusses waiting times; 12 months is a careful default | 8 |
| R-ISO-02 | Taking isotretinoin now, not pregnant (D-46) | Gentle basics only: cleanser, moisturiser, and sunscreen whose name states SPF 30 or more. No targeted products; exclude exfoliating acids, salicylic acid, retinoids, benzoyl peroxide, fragrance and drying cleansing agents, and basics whose name says they are a treatment (azelaic acid, dark spot, peel and so on). Replaces R-ISO-01 for this user | [NHS isotretinoin](https://www.nhs.uk/medicines/isotretinoin-roaccutane/); [SkinGP](https://skingp.ie/isotretinoin-skincare), one clinic (fragrance, cleanser, moisturiser). Drying cleansers and the name check are careful defaults | |
| R-RX-01 | Uses a prescribed skin product | No targeted actives; basics only; "ask your prescriber" | Careful default; partly [NHS](https://www.nhs.uk/medicines/benzoyl-peroxide/) | 9 |
| R-PROC-01 | Skin procedure in the last 4 weeks | No targeted actives | Partly: [AAD microneedling](https://www.aad.org/member/clinical-quality/clinical-care/emerging-diseases/viral-trends/microneedling), [chemical peel review](https://pmc.ncbi.nlm.nih.gov/articles/PMC3047741/). 4 weeks is a careful default | for reviewer |
| R-COND-01 | Eczema or rosacea | No acids or retinoids; exclude fragrance | Partly: [AAD rosacea](https://www.aad.org/public/diseases/rosacea/triggers/tips), [AAD eczema](https://www.aad.org/public/diseases/eczema/types/atopic-dermatitis/atopic-dermatitis-coping) | for reviewer |
| R-COND-02 | Any other known skin condition | No targeted actives | Careful default; partly [NHS psoriasis](https://www.nhs.uk/conditions/psoriasis/) | for reviewer |
| R-ALG-01 | Ingredient on the user's avoid list | Exclude the product | User statement; [NHS contact dermatitis](https://www.nhs.uk/conditions/contact-dermatitis/) | |
| R-ING-01 | No readable ingredient list | Exclude the product | Flowchart C6; design choice | |
| R-HIST-01 | The user earlier reported a reaction to this product, mild or serious | Never suggest it again. A product the user typed in is matched to the shop by its normalised name (case, spacing and punctuation ignored). Deleting the report lifts this, except after a red flag, where the exclusion stays | [AAD testing products](https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products); owner decision D-26 | |
| R-HQ-01 | Every user, with or without safety answers | Never suggest a product containing hydroquinone | [FDA warning](https://www.fda.gov/consumers/health-fraud-scams/fda-warns-consumers-skin-products-containing-mercury-andor-hydroquinone); owner decision D-26 | |

### Routine and use rules

| Id | Rule | Source |
|---|---|---|
| R-ONE-01 | One new product at a time: no new choice while a product is being patch tested, is waiting for its first check-in, or a from-scratch plan is unfinished. Replacing that same product is allowed | Flowchart; [AAD](https://www.aad.org/public/diseases/acne/DIY/wont-clear) |
| R-PATCH-01 | Patch test twice a day for 7 to 10 days on a coin-sized spot (inner arm or elbow) before face use | [AAD testing products](https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products) |
| R-D1-01 | Check-in starts with the red-flag question. The reaction chat opens straight to typing, with the warning signs listed above the box, each tappable. Both are built from the same rule file as A2; a yes or a tapped sign ends the chat. **Differs from the flowchart** for the chat (D-22) | Flowchart; owner decision D-22; rules R-EMG and R-DERM |

### Routine compatibility rules (draft)

"Strong active" means a retinoid, exfoliating acid, salicylic acid or benzoyl peroxide. A **block** means SkinWise never suggests such a combination; a **warning** is shown to the user.

| Id | Rule | Effect | Source |
|---|---|---|---|
| R-CLASH-01 | Retinoid and an exfoliating or salicylic acid in the same routine | Block | [US adapalene label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0739d631-171b-42a8-bd55-0022b8df2d8a) (irritation precaution) |
| R-CLASH-02 | Vitamin C with a retinoid | Allowed only as vitamin C in the morning and retinoid in the evening | Flowchart C6; partly [Cleveland Clinic](https://health.clevelandclinic.org/anti-aging-skin-care) |
| R-CLASH-03 | Benzoyl peroxide and a retinoid at the same time of day | Block | Careful default, partly [AAD guideline summary](https://www.aafp.org/afp/2025/1100/practice-guidelines-acne-management) (mainly tretinoin) |
| R-LOAD-01 | More than one strong active at the same time of day | Block | Partly: [FDA acne rules](https://www.ecfr.gov/api/renderer/v1/content/enhanced/current/title-21?part=333&subpart=D) |
| R-BAL-01 | A drying cleanser or targeted product (salicylic acid, benzoyl peroxide, strong sulfates) | The routine must include a moisturiser; a cleanser without these is preferred next to a drying targeted product | Partly: [AAD retinoids](https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/retinoid-retinol) |
| R-SUN-01 | Retinoid or acid | A morning sunscreen must be in the routine, started before the active | [AAD retinoids](https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/retinoid-retinol), [FDA alpha hydroxy acids](https://www.fda.gov/cosmetics/cosmetic-ingredients/alpha-hydroxy-acids) |
| R-UNK-01 | A current product has no readable ingredient list | Say the check is incomplete; suggest and accept no product with a strong active. Recognised ingredients in a partial list still count in the clash rules | Careful default |
| R-CUR-01 | A product the user already uses contains an ingredient that their newest safety answers exclude (R-PREG-01 to R-PREG-03, R-ISO-01, R-RX-01, R-PROC-01, R-COND-01, R-COND-02), or that is on their avoid list (R-ALG-01), or hydroquinone for any user (R-HQ-01, needs no safety answers) | A warning in its own section: "Ask your doctor or pharmacist whether this suits you". It never tells the user to stop and never diagnoses. A skipped answer is worded "you did not answer, so we assume yes". Uses the newest assessment whatever its age; none, or a stop, means "answer the safety questions again to see these". Ingredient tags only: the product's category alone triggers nothing | Owner decision D-24; wording for the reviewer |

Problems in the user's **current** routine are shown as warnings with the reason; SkinWise does not change anything on its own. If a block rule is broken, the screen offers "Start from scratch".

A rule marked "partly", "careful default" or "design choice" is not fully proven by a source. It must be reviewed before real users.

### Which items a check counts

`STOPPED` and `PLANNED` items never count.

| Check | Counts |
|---|---|
| Routine screen | `IN_USE` and `PATCH_TESTING` |
| Replace search and choose | `IN_USE` and `PATCH_TESTING`, without the item being replaced. A candidate is dropped only if it **adds** a finding the kept routine does not already have |
| New from-scratch plan | The plan's own products |
| Start using | `IN_USE`, without the item being replaced. In a from-scratch plan, a moisturiser later in the same plan satisfies R-BAL-01 |

## Ingredient safety lists

Exclusion rules never depend on the C5 explanation table. Their names and synonyms are constants in `backend/app/domain/ingredient_lists.py`, with a source and sign-off like the rules, so they cannot be empty or unloaded.

- Lists: retinoids (every form, including retinyl esters, retinaldehyde, adapalene, tazarotene and trifarotene), hydroquinone, exfoliating acids (azelaic acid is **not** one), salicylic acid (including its common salts and willow bark), benzoyl peroxide, vitamin C and its derivatives, drying cleansing agents, fragrance (the words "fragrance" and "parfum" plus the named EU allergens), pregnancy avoid (R-PREG-03; for plants only the **oil** counts, not an extract) and pregnancy preferred (R-PREG-04).
- The user's own pasted ingredient lists are matched against the same lists.
- Label names are normalised before matching: case, spacing, percentages, bracketed alternatives such as "Aqua (Water)". Commas inside a name ("1,2-Hexanediol") do not split it.
- "No targeted actives" means: no `TARGETED` category, and no ingredient from the retinoid, acid, hydroquinone or benzoyl peroxide lists. "Basics only" means cleanser, moisturiser and sunscreen that pass this.
- A list is **readable** only if it comes from the page's labelled full-ingredient section, there is exactly one such section, it has at least 5 names and no "..." or "etc.". Otherwise R-ING-01 excludes the product.
- Known limit: a name missing from a list is not caught. The reviewer signs the lists as well as the rules.

## The safety gate

- A search, a product choice and "start using" are allowed only when the user's **newest** assessment (across all sessions) is PROCEED or PROCEED_WITH_CAUTION, was made in this login session, is under 12 hours old and uses the current rules version.
- A warning sign found in a typed message and **not yet answered** fails the gate. The question is shown again until it is answered.
- **Every stop is recorded**, whether it comes from A2, the reaction chat, check-in or the free-text safety question. It is saved as an assessment (rule ids only), so it overrides any earlier "proceed".
- Warning-sign fields have no default. A missing field is an error, never "no". A partial submission can produce a stop, never a proceed.
- The stop screen shows even if saving the stop fails.

## How the safety questions work

- The full question list, what each answer does and what "skip" does: [03-inputs.md](20-skinwise-mvp/2-design/03-inputs.md).
- Asked on every visit, pre-filled from last time. A returning user confirms them with "No, nothing new" (D-45).
- **Current warning signs are never pre-filled.** The user answers them fresh each time (D-08), in one list with "None of these". An untouched list is never a "no".
- After 30 days the user is asked to go through every question again (answers pre-filled).
- Skipping a question gives the careful result (D-09). Warning signs cannot be skipped.
- After a stop from a reaction or a check-in, the form also asks the R-DERM-07 question, until a "proceed" is saved.
- Emergency and dermatologist results end the journey. Re-answering the questions is the only way back.

## AI guardrails

| Risk | Guardrail |
|---|---|
| AI recommends an unsafe product | It only sees products that passed the code filters; unknown ids are rejected |
| Instructions hidden in a product page or user text | Passed as data in a separate field; the jobs get no tools and must fit a schema. The agent (D-34) has only fixed tools that read, and it cannot choose or start a product; code checks every answer |
| Typed text mentions a warning sign | A code keyword list runs on the reaction message first. A hit asks the explicit yes/no safety question at once, before any AI call; the AI also looks after a "no", or when there was no hit. Neither can clear a flag. Until the question is answered the safety gate fails. The keyword check works when the AI is down |
| AI misreads a reaction message | Output is limited to fixed sets and to ids of the user's own routine items; the app shows what it recorded, with Change and Delete; unclear means the user picks |
| User types instructions into the reaction chat | The only possible output is a reaction record. The AI cannot change the profile, allergies, safety answers or results, and writes nothing the user sees |
| AI sounds like a doctor | Results are labelled "AI explanation" and "not a diagnosis"; the prompt asks for short reasons and code trims them |
| AI text contradicts safety advice | Patch test and safety cautions are written by code. AI text containing a link is dropped. The search jobs send only length-capped names and ingredient tokens in a checked format; for the user's own products, only ingredient names found on the safety lists |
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
| AI spend | Per user 30 AI calls an hour; `AI_DAILY_CALL_LIMIT` for the whole app (default 200); `max_tokens` per job; with Claude, a spend limit set by the owner in the Console |
| Network | The web port is bound to `127.0.0.1`; the API port is not published |
| Error logs | SQL parameters hidden; database and validation errors log type and place only; rejected input is not echoed; AI SDK debug logging off |
| Secrets | `.env` only, never committed; no keys in images or logs |
| Containers | Non-root user; pinned image versions |

## Privacy (prototype)

- Test data only. No real users until the legal questions (19, 20) are answered.
- Safety answers stay in our database and are not sent to the AI.
- Skin details, goals, climate and ingredient names **are** sent to the AI.
- The typed reaction message and the names of the user's routine products **are also** sent to the AI (D-22). The message is health data and may contain anything the user writes; the screen says so before sending.
- Questions to "Ask SkinWise" **are also** sent to the AI (D-34). Messages with health words or warning signs are stopped by code first, but a word list cannot catch everything: allergies typed there still reach the AI.
- No health data in logs. Users can delete their account and all data; only the number of AI calls stays, without an owner.
- Reporting a reaction saves it: there is no separate "save" button (D-14). The screen says so **before** the user sends it, and every report can be deleted. Deleting a report lets the product be suggested again, except after a red flag (R-HIST-01). Check-in details are saved the same way.
- The chats of "Ask SkinWise" are stored until the user deletes them (D-43). They can hold health details. Such a line is never sent to the AI, also not later from the saved chat. Deleting a chat does not delete a reaction report.
- The user's current routine is stored and can be deleted.
- Ingredient risk notes are information with a source, not a safety score. EWG-style scores never decide what is excluded.
