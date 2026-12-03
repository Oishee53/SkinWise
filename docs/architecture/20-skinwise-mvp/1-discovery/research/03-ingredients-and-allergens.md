# Research 03: Ingredient data and allergens

Used by: A1 allergies, B1 step 4 (check ingredients), C5 ingredients explained, C6 routine check.
Status: first pass.

## Official ingredient sources

| Source | What it gives | Access | Notes |
|---|---|---|---|
| EU CosIng (European Commission) | Official INCI names, functions, restrictions | [Annex III CSV export (API)](https://api.tech.ec.europa.eu/cosing20/1.0/api/annexes/III/export-csv) | Free, official. Best base for "restricted ingredient" rules. |
| EU Cosmetics Regulation 1223/2009, Annex III | Restricted substances with max % and conditions | [ECHA searchable Annex III](https://echa.europa.eu/cosmetics-restricted-substances) | Amended often (e.g. 2024/996). Store the version date. |
| EU Regulation 2023/1545 | Fragrance allergens that must be named on labels (expanded from 26 to 80+) | [EUR-Lex 2023/1545](https://eur-lex.europa.eu/eli/reg/2023/1545/oj), [Commission page](https://single-market-economy.ec.europa.eu/sectors/cosmetics/cosmetic-products-specific-topics/fragrance-allergens-labelling_en) | New products from 31 July 2026; old stock allowed until 31 July 2028. Thresholds reported as 0.001% leave-on, 0.01% rinse-off (check Annex III text). |
| ASEAN Cosmetic Directive annexes | Similar restricted lists for the region | [ASEAN Annex III PDF](https://asean.org/wp-content/uploads/2026/07/Annex-III_Release_22nd-June-2026-clean.pdf) | Bangladesh registration reportedly cross-checks ASEAN lists (unverified, see research 04). |

## Product + ingredient list sources

| Source | What it gives | Notes |
|---|---|---|
| [Open Beauty Facts](https://wiki.openfoodfacts.org/API/OpenBeautyFacts) | Open database of cosmetics: ingredients, labels, barcodes. JSON API. Open Database Licence. | Volunteer data; coverage of products sold in Bangladesh unknown. Its own docs say ingredient and allergen parsing is experimental, so **do not rely on its allergen parsing**. |

## What this means for SkinWise

- **Fragrance allergy (A1 "avoid fragrance")** needs more than the word "Parfum": the label may list individual allergens (linalool, limonene, etc.). The 2023/1545 list gives the names to match.
- **"Unknown ingredient list"** (C6 "no full ingredient list, cannot be checked") is a real, common case. Proposal: the product is never shown as safe; it is shown as "cannot be checked".
- **Label order** is a rough guide to amount; exact % is usually unknown (matches C5 text). Rules that need a % (e.g. pregnancy cut-offs) can only use the label if the brand states it.
- **Clash rules** (vitamin C + retinoid timing, acids + sunscreen required) need a cited source per rule. Not researched yet.

## Open questions for the owner

1. Use EU lists (CosIng, Annex III) as the base for Bangladesh, or a local DGDA list if it exists?
2. Who writes and signs the "clash" rules table for C6?
3. How often do we refresh the ingredient lists?
