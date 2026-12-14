# Research 02: Pregnancy and medicines

Used by: A2 safety questions, A3 "proceed with cautions", B1 ingredient filter, C6 routine check.
Status: first pass. Pharmacist or dermatologist must confirm.

## Update 2026-12-13: what SkinWise does now

The text below this section is the first pass from 2026-12-03, kept as written. **The current rules are in [05-guardrails-and-security.md](../../../05-guardrails-and-security.md).** Sources are in [09-safety-sources.md](../../../09-safety-sources.md), section 4.

These apply when the user is pregnant, breastfeeding, trying to conceive, or skips the question:

| | Ingredients | Rule |
|---|---|---|
| Blocked | Retinoids, hydroquinone (hydroquinone is blocked for every user) | R-PREG-01, R-HQ-01 |
| Blocked at any strength | Salicylic acid, benzoyl peroxide, AHA acids such as glycolic and lactic | R-PREG-02 |
| Blocked | Oxybenzone, octinoxate, homosalate, avobenzone; rosemary, sage, clary sage, jasmine and juniper oils; bakuchiol | R-PREG-03 |
| Listed first | Mineral sunscreen, azelaic acid, niacinamide, vitamin C, hyaluronic acid | R-PREG-01, R-PREG-04 |

- R-PREG-03 and most of R-PREG-04 come from five shop and blog articles the owner supplied (decision D-29). They are weak sources.
- Each result says to ask a doctor before using a new product.
- **Isotretinoin:** the rule now waits **12 months** (R-ISO-01), not the 6 months proposed below.
- **Open questions 1 and 2 below:** current defaults are "same rules as pregnancy" and "block at any strength". A pharmacist or dermatologist still has to confirm.

## Ingredients to avoid in pregnancy

Source: [AAD: Pregnancy skin care](https://www.aad.org/public/everyday-care/skin-care-secrets/routine/pregnancy-skin-care)

| Avoid | Examples |
|---|---|
| Retinoids (all) | Isotretinoin, tretinoin, tazarotene (prescription); retinol, adapalene (over the counter) |
| Hydroquinone | Skin lightening |
| 5-fluorouracil | Prescription cream |

**Limited amounts OK (per AAD):** some phthalates, phenol.
**Sunscreen in pregnancy:** AAD recommends physical (mineral) sunscreen with zinc oxide and/or titanium dioxide.

**Low-dose acne actives:** a secondary source says AAD considers low-dose benzoyl peroxide and salicylic acid OK. **Not verified** on the AAD page itself. Concern is mainly high concentrations (peels). Needs a pharmacist answer: what % is the cut-off?

**Breastfeeding and "trying to conceive":** not covered in this pass. Default proposal: treat the same as pregnancy until a pharmacist says otherwise.

## Isotretinoin (A2 question "taken before, finished when?")

| Rule | Source |
|---|---|
| Package insert: stop 6 months before cosmetic procedures (waxing, dermabrasion, chemical peels, laser) | [PubMed consensus paper](https://pubmed.ncbi.nlm.nih.gov/28498204/) |
| US leaflet: avoid waxing and smoothing procedures at least 6 months after stopping | [UW Health leaflet](https://healthonline.washington.edu/sites/default/files/record_pdfs/Isotretinoin.pdf) |
| UK NHS trust: avoid laser resurfacing and microdermabrasion 6 to 12 months; waxing 1 month | [Royal Berkshire NHS](https://www.royalberkshire.nhs.uk/media/gmhfza0a/isotretinoin-aftercare-advice-faq_oct24.pdf) |
| Skin may stay fragile up to 6 months after finishing | [Frimley Health NHS](https://fhft.nhs.uk/media/7409/d_001-isotretinoin-post-treatment-information.pdf) |

**Proposal for SkinWise rule:**
- On isotretinoin now -> no actives, no exfoliants; route to the prescribing doctor (A4).
- Finished less than 6 months ago -> no exfoliating acids, no retinoids, no peels; gentle routine only.
- Sources disagree (6 vs 6 to 12 months). The owner or a dermatologist picks the number.

## Other prescriptions (A2 "prescribed skin products")

Not researched yet. Needed: a list of common prescription topicals in Bangladesh (tretinoin, adapalene, clindamycin, benzoyl peroxide, azelaic acid, steroid creams) and which over-the-counter actives clash with them. Proposal: if the user has any prescription skin product, SkinWise does not add actives and shows "ask your prescriber".

## Open questions for the owner

1. Breastfeeding and trying to conceive: same rules as pregnancy?
2. Salicylic acid and benzoyl peroxide in pregnancy: allowed up to what %?
3. Isotretinoin waiting period: 6 months or 12?
4. Who maintains the prescription-drug clash list?
