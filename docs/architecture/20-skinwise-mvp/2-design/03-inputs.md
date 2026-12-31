# Inputs: every question and what it does

Added after the design review so that no safety behaviour is invented during coding. Draft until the medical reviewer signs. Rule ids are in [05-guardrails-and-security.md](../../05-guardrails-and-security.md).

## Warning signs (A2)

Required, never pre-filled, cannot be skipped. Shown as one list to tick, with "None of these" (D-45); each is sent as yes or no.

| Question | Rule |
|---|---|
| Swelling of face, lips, mouth, tongue or throat, a tight throat, or trouble swallowing? | R-EMG-01 |
| Trouble breathing, or blue, grey or pale lips or skin? | R-EMG-02 |
| Eye injury, or something harmful in the eye? | R-EMG-03 |
| Feeling faint, dizzy or confused, with swelling or a skin infection? | R-EMG-04 |
| A spreading rash with blisters or peeling skin, or with sores in the mouth or eyes? | R-EMG-05 |
| A rash that does not fade when you press it? | R-EMG-06 |
| Painful hot swollen skin or pus, together with a very high temperature or shivering? | R-EMG-07 |
| Painful hot swelling, pus, golden crusted sores, or fever? | R-DERM-01 |
| A rash that is spreading fast? | R-DERM-02 |
| A mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks? | R-DERM-03 |
| Deep painful spots? | R-DERM-04 |
| Acne not better after 8 weeks of treatment? | R-DERM-05 |

R-DERM-07 (reaction to a product) is asked in the reaction chat and at check-in, together with the emergency questions above. After a stop from either, the safety form asks it too, never pre-filled, until a "proceed" is saved.

## Health questions (A2)

Pre-filled from last time.

| Question | Answers | "Yes" does | "Skip" does |
|---|---|---|---|
| Pregnant, breastfeeding or trying? | yes, no, skip | R-PREG-01 to R-PREG-04 | Same as yes |
| Using a prescribed skin product? | yes, no, skip | R-RX-01 | Same as yes |
| Taking isotretinoin now? | yes, no | R-ISO-02 (gentle basics only); R-DERM-06, a stop, if the pregnancy answer is yes or skipped (D-46) | Not allowed |
| Finished isotretinoin in the last 12 months? | yes, no, skip | R-ISO-01 | Same as yes |
| Skin procedure in the last 4 weeks (peel, laser, injections, waxing)? | yes, no, skip | R-PROC-01 | Same as yes |
| Known skin condition? | all that apply: eczema, rosacea, perioral dermatitis (rash around the mouth, nose or eyes), other; or none; or skip | Every matching rule applies: R-COND-01, R-COND-02; any perioral choice is a stop (R-DERM-08) | Both caution rules apply; a skip never triggers R-DERM-08 |

- After 30 days the form opens with every section expanded and asks the user to check each answer.
- Before that, the last answers are shown in one line: "No, nothing new" sends them again, "Yes, change them" opens the questions (D-45).
- The flowchart's "marks that stay dark for months" question drives no rule, so version 1 does not ask it.

## Profile (A1)

| Field | Choices | Used by |
|---|---|---|
| Age band (at registration) | under 18, 18 to 49, 50+ | R-AGE-01; 50+ waits for question 13 |
| Skin type | oily, dry, combination, normal, not sure | AI shortlist |
| Acne-prone? Dehydrated (tight or flaky)? Sensitive? | yes, no, not sure | AI shortlist |
| Top goal, plus up to 2 other concerns | breakouts, dark marks, dryness, oiliness, uneven or dull skin, fine lines, sun protection | AI shortlist, check-in dates |
| Weather now | hot and humid, cool and dry (pre-selected by month) | AI shortlist |
| Mostly in air-conditioning? | yes, no | AI shortlist |
| Avoid list | pick-list of common allergens, plus typed entries | R-ALG-01 |
| Budget | most BDT per product | Hard filter |

- A typed avoid entry that matches no known name is kept and matched as exact text, and the user is told it was not recognised.
- Version 1 has no "2 quick questions" for skin type: the user picks "not sure".
- Sensitive skin drives no exclusion yet (open question 22).
- "Prefer mineral sunscreen" (R-PREG-01) and "preferred ingredients first" (R-PREG-04) are applied by code, after the AI orders the products: mineral sunscreens first, then products with a preferred ingredient, then the rest.

## The two buttons

| Button | Then asks |
|---|---|
| I have a routine | Current products, then which one to replace or which category to add |
| Start from scratch | Nothing more |

## Current routine (per product)

| Field | Choices |
|---|---|
| Category | cleanser, moisturiser, sunscreen, targeted, other (toner, essence and so on) |
| When used | morning, evening, both |
| Which product | pick from our catalogue by name; or paste the ingredient list; or name only (marked unknown) |

## Reaction chat (D1)

The chat opens straight to typing: the user writes what happened, at most 500 characters, in English (D-22). Above the box the warning signs are always listed (the emergency ones and the see-a-doctor ones), each tappable. Available any time. The screen says before sending that the message is saved, can be deleted, and is read by an AI service.

What the AI reads out of the message, each from a fixed set:

| Field | Values | If not stated |
|---|---|---|
| Product | one from the user's routine | Ask the user to pick |
| Symptoms | stinging, redness, itching, burning, dryness, breakouts, and the warning signs | Ask the user to pick |
| Started after | minutes, hours, days | Left empty |
| Strength | 1 to 5 | Left empty |
| Eased after washing | yes, no | Left empty |

The same fields as pick lists are the fallback when the AI cannot be used.

## Not decided until slice 4

Which Skinnora category pages map to each category, and the list of Korean brands. Both need a look at the real site.
