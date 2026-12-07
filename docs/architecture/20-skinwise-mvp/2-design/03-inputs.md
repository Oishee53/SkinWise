# Inputs: every question and what it does

Added after the design review so that no safety behaviour is invented during coding. Draft until the medical reviewer signs. Rule ids are in [05-guardrails-and-security.md](../../05-guardrails-and-security.md).

## Warning signs (A2)

Required, never pre-filled, cannot be skipped. Each is yes or no.

| Question | Rule |
|---|---|
| Swelling of face, lips, mouth, tongue or throat? | R-EMG-01 |
| Trouble breathing? | R-EMG-02 |
| Eye injury, or something harmful in the eye? | R-EMG-03 |
| Feeling faint, dizzy or confused, with swelling or a skin infection? | R-EMG-04 |
| Painful hot swelling, pus or fever? | R-DERM-01 |
| A rash that is spreading fast? | R-DERM-02 |
| A mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks? | R-DERM-03 |
| Deep painful spots? | R-DERM-04 |
| No improvement after 8 weeks of treatment? | R-DERM-05 |

R-DERM-07 (reaction to a product) is asked in the reaction chat and at check-in, together with the emergency questions above.

## Health questions (A2)

Pre-filled from last time.

| Question | Answers | "Yes" does | "Skip" does |
|---|---|---|---|
| Pregnant, breastfeeding or trying? | yes, no, skip | R-PREG-01, R-PREG-02 | Same as yes |
| Using a prescribed skin product? | yes, no, skip | R-RX-01 | Same as yes |
| Taking isotretinoin now? | yes, no | R-DERM-06 | Not allowed |
| Finished isotretinoin in the last 12 months? | yes, no, skip | R-ISO-01 | Same as yes |
| Skin procedure in the last 4 weeks (peel, laser, injections, waxing)? | yes, no, skip | R-PROC-01 | Same as yes |
| Known skin condition? | none, eczema, rosacea, other, skip | R-COND-01 or R-COND-02 | Both apply |

- After 30 days the form opens with every section expanded and asks the user to check each answer.
- "Is there anything new?" opens the same full form.
- The flowchart's "marks that stay dark for months" question drives no rule, so version 1 does not ask it.

## Profile (A1)

| Field | Choices | Used by |
|---|---|---|
| Age band (at registration) | under 18, 18 to 49, 50+ | R-AGE-01; 50+ waits for question 13 |
| Skin type | oily, dry, combination, normal, not sure | AI ranking |
| Top goal, plus up to 2 other concerns | breakouts, dark marks, dryness, oiliness, uneven or dull skin, sun protection | AI ranking, check-in dates |
| Avoid list | pick-list of common allergens, plus typed entries | R-ALG-01 |
| Budget | most BDT per product | Hard filter |
| Looking for | cleanser, moisturiser, sunscreen, targeted | Search category |

- A typed avoid entry that matches no known name is kept and matched as exact text, and the user is told it was not recognised.
- Version 1 has no "2 quick questions" for skin type: the user picks "not sure".
- Sensitive skin drives no rule yet (open question 22).
- "Prefer mineral sunscreen" (R-PREG-01) is applied by code: matching sunscreens are listed first after the AI orders them.

## Reaction chat (D1)

After the red-flag question: which products (from the routine, or typed); symptoms (stinging, redness, itching, burning, dryness, breakouts); started after minutes, hours or days; strength 1 to 5; eased after washing; one free-text box.

## Not decided until slice 3

Which Skinnora category pages map to each category. This needs a look at the real site.
