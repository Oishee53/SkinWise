# Research 07: Privacy of health data

Used by: A1, A2 (pregnancy, medicines, conditions), D2 reaction history, E saved check-ins.
Status: first pass. Not legal advice; a lawyer should confirm before launch.

## Bangladesh: Personal Data Protection Ordinance 2025

| Point | Source |
|---|---|
| Approved by cabinet on 9 October 2025 | [Jago News](https://www.jagonews24.com/en/national/news/86241), [Dhaka Tribune](https://www.dhakatribune.com/bangladesh/393590/bangladesh-government-approves-personal-data) |
| Reported gazetted in November 2025 (one law firm says it still awaited formal promulgation) | [Prothom Alo](https://en.prothomalo.com/bangladesh/government/teeopu4dfv), [TBS News](https://www.tbsnews.net/node/1281356), [Mahbub Law](https://mahbub-law.com/key-highlights-of-the-personal-data-protection-ordinance-2025-for-businesses) |
| Health data is a sensitive category with extra protection | [The Daily Star key takeaways](https://www.thedailystar.net/tech-startup/news/bangladeshs-personal-data-protection-ordinance-2025-key-takeaways-4015401) |
| Applies to anyone processing Bangladeshi citizens' data, including foreign companies | Same sources |
| Cross-border transfer only with equivalent protection; some data classes must stay in Bangladesh | Same sources |

**Not found yet:** exact consent rules for health data, children's data rules, data storage location rules for health data, penalties. Need the gazetted text.

## What SkinWise collects that is sensitive

- Pregnancy, breastfeeding, trying to conceive
- Medicines (isotretinoin, prescriptions)
- Skin conditions (diagnosed or not)
- Reactions and symptoms (D1, D2, E)
- Label photos and possibly face photos
- Age band (not birth date, per A1)

## Proposals (privacy by design)

- Collect only what the current request needs (A1 already says "fields appear only when they matter").
- Every sensitive question can be skipped (A2 already says this).
- Reaction history and check-ins are saved only with an explicit tick, and can be deleted any time (D2, E already say this). *Changed by the owner on 2026-12-08 (D-14): reporting saves it, with a notice before sending. Needs a legal check before real users.*
- No health data in logs (already in coding standards section 5).
- Decide where data is stored (Bangladesh or abroad) before choosing a cloud provider or LLM provider, because prompts sent to an LLM contain health data.

## Open questions for the owner

1. Is the ordinance in force, and does health data have to stay in Bangladesh?
2. Can health data be sent to a foreign LLM API? If yes, under what agreement?
3. How long do we keep reaction history if the user does not delete it?
4. Do we need a lawyer review before the first real users?
