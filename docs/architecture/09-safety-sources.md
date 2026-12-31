# 09 Safety sources

Sources behind the fixed safety rules in [05-guardrails-and-security.md](05-guardrails-and-security.md). Researched 2026-12-09 and 2026-12-10.

**None of this is medical advice. The project rules are still unreviewed by a clinician.** "Suggested rule" lines are proposals for the owner and the reviewer.

**Update 2026-12-10:** the owner accepted five changes and the source links (decision D-26), and they are now in 05. The text below describes the rules **as they were before** those changes. Suggestions not listed in D-26 have not been applied.

**Update 2026-12-13:** the owner supplied five pregnancy articles (S-53 to S-57), applied as decision D-29. See the end of section 4.

It extends the first-pass notes in [research/](20-skinwise-mvp/1-discovery/research/README.md). Where it disagrees with them or with 05, it says so.

## How to read the verdicts

| Verdict | Meaning |
|---|---|
| SUPPORTED | A source read for this file says what the rule says, or something more careful |
| PARTLY SUPPORTED | A source backs the idea, but not the exact number, scope or action; or another source disagrees |
| NO GOOD SOURCE FOUND | Nothing read for this file backs it; it is a design choice or a careful default |

## Read this first: where the rules and the sources disagree

1. **Fever, spreading or peeling rash may be an emergency, not a dermatologist visit.** NHS says call 999 for cellulitis with a very high temperature or shivering [S-04], for a rash that does not fade when pressed [S-05], and (for suspected Stevens-Johnson syndrome) for a spreading, blistered or peeling rash [S-06]. R-DERM-01, R-DERM-02 and R-DERM-07 send these to "see a dermatologist".
2. **R-HIST-01 shows a product again after a reaction.** AAD says not to use it again [S-17]; FDA says the same after a serious reaction [S-32].
3. **R-DERM-05 (no change after 8 weeks) does not fit dark marks.** AAD gives 6 to 12 months for dark spots to fade [S-26]. For acne, NHS and a US medicine label allow 12 weeks [S-09] [S-33]. The check-in design (slice 7a) fires the rule for any product.
4. **R-CUR-01 never says "stop".** The US label for an over-the-counter retinoid says to stop and ask a doctor on becoming or planning to become pregnant [S-33].
5. **R-PREG-02 is stricter than the sources.** NHS says benzoyl peroxide can usually be used in pregnancy [S-09]; AAD limits only high-dose (over 2%) salicylic acid and says to use these sparingly [S-23].
6. **R-CLASH-03 is stricter than clinical practice.** Benzoyl peroxide with adapalene is an approved combined medicine [S-34]; the problem is mainly tretinoin [S-28].
7. **The source named for R-DERM-07 does not say it.** The AAD testing page does not mention blisters, widespread redness, intense itching or severe pain [S-17].
8. **Hydroquinone is excluded only for some users.** FDA tells everyone not to use over-the-counter lightening products with hydroquinone or mercury [S-50]. SkinWise can currently suggest hydroquinone for dark marks to a user who is not pregnant.

## Source register

Trust tiers: **Reg** = regulator or national health body; **Prof** = professional body; **Peer** = peer-reviewed article; **Hosp** = major hospital; **Gov-2** = government agency summarising another country's law; **Shop/blog** = a shop, clinic, blog or trade-show page, which is not a medical authority.

"Page date" is the date the page itself shows. NHS pages marked "overdue" are past their own review date.

| Id | Organisation | Title | URL | Page date | Read | Tier |
|---|---|---|---|---|---|---|
| S-01 | NHS (UK) | Angioedema | https://www.nhs.uk/conditions/angioedema/ | 2026-08 | 2026-12-09 | Reg |
| S-02 | NHS | Anaphylaxis | https://www.nhs.uk/conditions/anaphylaxis/ | 2023-06, overdue | 2026-12-09 | Reg |
| S-03 | NHS | Eye injuries | https://www.nhs.uk/conditions/eye-injuries/ | 2026-03 | 2026-12-09 | Reg |
| S-04 | NHS | Cellulitis | https://www.nhs.uk/conditions/cellulitis/ | 2024-04 | 2026-12-09 | Reg |
| S-05 | NHS | Sepsis | https://www.nhs.uk/conditions/sepsis/ | 2026-05 | 2026-12-09 | Reg |
| S-06 | NHS | Stevens-Johnson syndrome | https://www.nhs.uk/conditions/stevens-johnson-syndrome/ | 2026-03 | 2026-12-09 | Reg |
| S-07 | NHS | Moles | https://www.nhs.uk/conditions/moles/ | 2023-07, overdue | 2026-12-09 | Reg |
| S-08 | NHS | Acne | https://www.nhs.uk/conditions/acne/ | 2026-09 | 2026-12-09 | Reg |
| S-09 | NHS | Benzoyl peroxide | https://www.nhs.uk/medicines/benzoyl-peroxide/ | 2026-09 | 2026-12-09 | Reg |
| S-10 | NHS | Isotretinoin | https://www.nhs.uk/medicines/isotretinoin-roaccutane/ | 2026-06 | 2026-12-09 | Reg |
| S-11 | NHS | Contact dermatitis | https://www.nhs.uk/conditions/contact-dermatitis/ | 2023-05, overdue | 2026-12-09 | Reg |
| S-12 | NHS | Atopic eczema | https://www.nhs.uk/conditions/atopic-eczema/ | 2024-09 | 2026-12-09 | Reg |
| S-13 | NHS | Rosacea | https://www.nhs.uk/conditions/rosacea/ | 2023-03, overdue | 2026-12-09 | Reg |
| S-14 | NHS | Psoriasis | https://www.nhs.uk/conditions/psoriasis/ | 2026-03 | 2026-12-09 | Reg |
| S-15 | NHS | Impetigo | https://www.nhs.uk/conditions/impetigo/ | 2024-06 | 2026-12-09 | Reg |
| S-16 | NHS medicines resources (relaying the European Medicines Agency) | Updated measures for pregnancy prevention during retinoid use | https://www.medicinesresources.nhs.uk/en/Medicines-Awareness/Safety-Alerts/Safety-alerts/Updated-measures-for-pregnancy-prevention-during-retinoid-use/ | not shown | 2026-12-09 | Reg |
| S-17 | American Academy of Dermatology (AAD) | How to test skin care products | https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products | 2021-08 | 2026-12-09 | Prof |
| S-18 | AAD | 9 things to try when acne won't clear | https://www.aad.org/when-acne-wont-clear | 2023-09 | 2026-12-09 | Prof |
| S-19 | AAD | What can clear severe acne? | https://www.aad.org/public/diseases/acne/derm-treat/severe-acne | not shown | 2026-12-09 | Prof |
| S-20 | AAD | 10 skin care habits that can worsen acne | https://www.aad.org/public/diseases/acne/skin-care/habits-stop | not shown | 2026-12-09 | Prof |
| S-21 | AAD | Acne: tips for managing | https://www.aad.org/public/diseases/acne/skin-care/tips | 2022-11 | 2026-12-09 | Prof |
| S-22 | AAD | Retinoid or retinol? | https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/retinoid-retinol | 2021-05 | 2026-12-09 | Prof |
| S-23 | AAD | Pregnancy skin care | https://www.aad.org/public/everyday-care/skin-care-secrets/routine/pregnancy-skin-care | 2025-06 | 2026-12-09 | Prof |
| S-24 | AAD | News release: dermatologist's guide to skincare (tweens and teens) | https://www.aad.org/news/dermatologist-guide-skincare | 2025-10 | 2026-12-09 | Prof |
| S-25 | AAD (member site) | At-home microneedling | https://www.aad.org/member/clinical-quality/clinical-care/emerging-diseases/viral-trends/microneedling | not shown | 2026-12-09 | Prof |
| S-26 | AAD | How to fade dark spots in darker skin tones | https://www.aad.org/public/everyday-care/skin-care-secrets/routine/fade-dark-spots | 2025-03 | 2026-12-09 | Prof |
| S-27 | American Academy of Pediatrics | Viral skin care trends for tweens and teens | https://www.healthychildren.org/English/ages-stages/teen/Pages/trendy-skin-care-for-tweens-and-teens-is-it-safe.aspx | 2026-10 | 2026-12-09 | Prof |
| S-28 | American Academy of Family Physicians (summary of the AAD acne guideline) | Acne management: guidelines from the AAD | https://www.aafp.org/afp/2025/1100/practice-guidelines-acne-management | 2025 | 2026-12-09 | Prof |
| S-29 | British Association of Dermatologists | Peri-oral dermatitis (patient leaflet) | https://www.skinhealthinfo.org.uk/condition/peri-oral-dermatitis | 2023-02, overdue | 2026-12-09 | Prof |
| S-30 | Primary Care Dermatology Society (UK) | Perioral dermatitis (patient leaflet) | https://www.pcds.org.uk/patient-info-leaflets/perioral-dermatitis | 2025-01 | 2026-12-09 | Prof |
| S-31 | US FDA, in the eCFR | 21 CFR 333 subpart D, topical acne drug products | https://www.ecfr.gov/api/renderer/v1/content/enhanced/current/title-21?part=333&subpart=D | current | 2026-12-09 | Reg |
| S-32 | US FDA | Drug safety communication on hypersensitivity with OTC acne products (Spanish version) | https://www.fda.gov/drugs/drug-safety-and-availability/comunicado-de-la-fda-sobre-la-seguridad-de-los-medicamentos-fda-advierte-sobre-reacciones-poco | 2014-06 | 2026-12-09 | Reg |
| S-33 | US FDA label on DailyMed | Differin (adapalene 0.1%) over-the-counter Drug Facts | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0739d631-171b-42a8-bd55-0022b8df2d8a | 2022-12 | 2026-12-09 | Reg |
| S-34 | US FDA label on DailyMed | Epiduo (adapalene and benzoyl peroxide) | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=67002593-3bd3-4e91-a48f-9f7483e579a0 | 2012-02 | 2026-12-09 | Reg |
| S-35 | US FDA | Alpha hydroxy acids | https://www.fda.gov/cosmetics/cosmetic-ingredients/alpha-hydroxy-acids | 2022-11 | 2026-12-09 | Reg |
| S-36 | US FDA | Questions and answers on OTC sunscreen actions | https://www.fda.gov/drugs/understanding-over-counter-medicines/questions-and-answers-fdas-regulatory-actions-over-counter-sunscreen | 2026-09 | 2026-12-09 | Reg |
| S-37 | European Commission, SCCS | Revision of the opinion on vitamin A (summary page) | https://health.ec.europa.eu/publications/revision-scientific-opinion-sccs157616-vitamin-retinol-retinyl-acetate-retinyl-palmitate_en | 2022-10 | 2026-12-09 | Reg |
| S-38 | European Commission, SCCS | Opinion on salicylic acid, children's exposure (summary page) | https://health.ec.europa.eu/publications/sccs-opinion-salicylic-acid-cas-no-69-72-7-ec-no-200-712-3-childrens-exposure_en | 2025-05 | 2026-12-09 | Reg |
| S-39 | European Commission | Fragrance allergens labelling | https://single-market-economy.ec.europa.eu/sectors/cosmetics/cosmetic-products-specific-topics/fragrance-allergens-labelling_en | not shown | 2026-12-09 | Reg |
| S-40 | Spring et al., JAMA Dermatology 153(8) | Isotretinoin and timing of procedural interventions: systematic review with consensus | https://jamanetwork.com/journals/jamadermatology/fullarticle/2632046 | 2017 | 2026-12-09 | Peer |
| S-41 | Mysore et al., J Cutan Aesthet Surg | Standard guidelines of care: procedures in patients on or recently on isotretinoin | https://pmc.ncbi.nlm.nih.gov/articles/PMC5820835 | 2017 | 2026-12-09 | Peer |
| S-42 | Anitha, J Cutan Aesthet Surg 3(3) | Prevention of complications in chemical peeling | https://pmc.ncbi.nlm.nih.gov/articles/PMC3047741/ | 2010 | 2026-12-09 | Peer |
| S-43 | Ly et al., Dermatology and Therapy | Treatment of acne vulgaris during pregnancy and lactation: narrative review | https://pmc.ncbi.nlm.nih.gov/articles/PMC9823189/ | 2022 | 2026-12-09 | Peer |
| S-44 | Cleveland Clinic | Chemical peels | https://my.clevelandclinic.org/health/treatments/11010-chemical-peels | 2021-03 | 2026-12-09 | Hosp |
| S-45 | Cleveland Clinic | Anti-aging skin care: ingredients and routine | https://health.clevelandclinic.org/anti-aging-skin-care | 2023-03 | 2026-12-09 | Hosp |
| S-46 | JETRO (Japan External Trade Organization) | Q&A on cosmetics import rules for Bangladesh (in Japanese) | https://www.jetro.go.jp/world/qa/04A-030125.html | 2025-08 | 2026-12-09 | Gov-2 |
| S-47 | AAD | 7 rosacea skin care tips | https://www.aad.org/public/diseases/rosacea/triggers/tips | 2024-04 | 2026-12-10 | Prof |
| S-48 | AAD | Atopic dermatitis skin care | https://www.aad.org/public/diseases/eczema/types/atopic-dermatitis/atopic-dermatitis-coping | 2023-10 | 2026-12-10 | Prof |
| S-49 | AAD | Itchy rash could be contact dermatitis | https://www.aad.org/public/everyday-care/itchy-skin/rash/itchy-rash-contact-dermatitis | 2020-12 | 2026-12-10 | Prof |
| S-50 | US FDA | FDA warns consumers of skin products containing mercury and/or hydroquinone | https://www.fda.gov/consumers/health-fraud-scams/fda-warns-consumers-skin-products-containing-mercury-andor-hydroquinone | 2026-08 | 2026-12-10 | Reg |
| S-51 | nidirect (Northern Ireland government) | Angioedema | https://www.nidirect.gov.uk/conditions/angioedema | not shown | 2026-12-10 | Reg |
| S-52 | Korea MFDS | Cosmetics approval process (English) | https://www.mfds.go.kr/eng/wpge/m_24/de011014l001.do | not shown | 2026-12-10 | Reg |
| S-53 | Depology (skincare shop) | What skincare ingredients to avoid during pregnancy | https://depology.com/blogs/news/what-skincare-ingredients-to-avoid-during-pregnancy | 2023-03 | 2026-12-13 | Shop/blog |
| S-54 | Lazada (online marketplace, Philippines) | Skincare and body care ingredients to avoid when pregnant | https://parenting.lazada.com.ph/skincare-and-body-care-ingredients-to-avoid-when-pregnant-a-safety-guide-ph/ | 2026-10 | 2026-12-13 | Shop/blog |
| S-55 | Clean Conscious Beauty (blog by a doctor) | Ingredients to use or avoid in anti-aging skincare during pregnancy | https://www.cleanconsciousbeauty.com/ingredients-to-use-or-avoid-in-anti-aging-skincare-during-pregnancy/ | not shown | 2026-12-13 | Shop/blog |
| S-56 | Skintology (clinic that sells products) | Skincare to avoid during pregnancy | https://www.skintologyhealth.com/blog/skincare-to-avoid-during-pregnancy | no year shown | 2026-12-13 | Shop/blog |
| S-57 | America's Beauty Show (trade show) | Pregnancy safe skincare: ingredients to avoid and to add | https://www.americasbeautyshow.com/blogs/in-the-loop/pregnancy-safe-skincare-the-ingredients-to-avoid-and-the-ones-to-add-to-your-routine | not shown | 2026-12-13 | Shop/blog |

S-18 also loads at the address used in 05 (`https://www.aad.org/public/diseases/acne/DIY/wont-clear`, checked 2026-12-10).

## 1. Emergency signs

**What the sources say**

- Call 999 if the lips, mouth, throat or tongue suddenly swell, breathing is very fast or difficult, the throat is tight or swallowing is hard, skin or lips turn blue, grey or pale, or the person becomes very confused, drowsy or dizzy, or faints [S-01] [S-02].
- Swelling of another part (hands, feet, genitals) without those signs is urgent, not 999 [S-01].
- Swelling with breathing problems, faintness, dizziness or collapse is 999 [S-51]. This page, cited in 05 for R-EMG-04, does not mention confusion; confusion is covered by [S-01] and [S-04].
- FDA lists throat tightness, trouble breathing, feeling faint, and swelling of the eyes, face, lips or tongue as a serious reaction to acne products needing emergency care [S-32].
- Eyes: go to A&E or call 999 for a strong chemical, a pierced or hit eye, changed sight, severe pain, light sensitivity, or inability to open or move the eye. Rinse a chemical out with clean lukewarm water for at least 20 minutes and take the container [S-03].
- Skin infection (cellulitis) with a very high temperature or shivering, fast heartbeat or breathing, purple patches, faintness, confusion or clammy skin is 999 [S-04].
- A rash that does not fade when pressed, with a person who seems very ill, is a sepsis warning: 999 [S-05].
- Stevens-Johnson syndrome starts with flu-like symptoms, then a spreading rash, blisters and peeling, with sores in the mouth or eyes: 999. It is usually caused by medicines, not cosmetics [S-06].

**Suggested rule**

- Keep R-EMG-01 to 04. Add tight throat, trouble swallowing, and blue, grey or pale lips.
- Add an emergency sign: skin blistering or peeling that is spreading, or with sores in the mouth or eyes.
- Add an emergency sign: a rash that does not fade when pressed.
- Move "skin infection signs with fever or shivering" from R-DERM-01 to emergency.
- On the eye screen, show "rinse with clean water for 20 minutes" first.

**Verdict:** R-EMG-01 to 04 SUPPORTED. The list is **incomplete** compared with [S-04], [S-05] and [S-06].

**Fever with rash (open item in the decisions file):** answered for adults by [S-05] (non-fading rash) and [S-06] (flu-like illness then spreading rash). Neither is a general "any fever with any rash" page.

## 2. When to see a doctor or dermatologist

**What the sources say**

- Painful, hot, swollen skin: urgent GP or NHS 111, not a routine dermatologist booking [S-04].
- Eczema that is blistered, crusted, leaking, pus-filled, painful, warm, suddenly worse, or with a high temperature: urgent GP (possible infection or eczema herpeticum) [S-12].
- Golden crusted sores (impetigo) need a pharmacist or GP and are contagious [S-15].
- Moles that change size, shape or colour, hurt, itch, bleed or crust, and new marks not gone after a few weeks: see a GP [S-07].
- Acne: see a dermatologist for cysts or nodules, or if shop treatments have not worked [S-18]; see a GP for deep painful spots, scarring, signs of infection, many spots, or an effect on mental health [S-08]. Severe acne usually needs a dermatologist, and treatment helps prevent scars [S-19].
- Time to judge acne treatment: at least 4 weeks, some improvement in 4 to 6 weeks [S-18]; 6 to 8 weeks before judging [S-20]; benzoyl peroxide, see someone if no better after 12 weeks [S-09]; adapalene, if no improvement after 3 months [S-33].
- Dark spots usually take 6 to 12 months to fade once the cause is stopped [S-26].

**Suggested rule**

- R-DERM-01 and 02: word the outcome as "see a doctor today", with the emergency signs of section 1 above it.
- R-DERM-04: add "spots that are scarring". Both [S-08] and [S-19] support it and no rule covers it.
- R-DERM-05: apply to acne only; do not fire for dark marks. Consider 12 weeks, or keep 8 weeks and record it as a careful default.

**Verdict:** R-DERM-03, 04 SUPPORTED. R-DERM-01, 02, 05 PARTLY SUPPORTED.

R-DERM-02 cites an HSE (Ireland) page that returned HTTP 403, so it was **not** re-read. The nearest NHS text on a spreading rash [S-06] treats it as 999 in the context of a possible drug reaction.

## 3. Age limits

**What the sources say**

- Tweens and teens should avoid retinol, vitamin C and exfoliating acids; a basic routine is cleanser, moisturiser and sunscreen [S-24] [S-27]. The AAP also lists fragrance, sulfates, alcohols and scrubs to avoid [S-27].
- Over-the-counter acne medicines are labelled from age 12: benzoyl peroxide [S-09], adapalene [S-33], adapalene with benzoyl peroxide [S-34].
- EU: salicylic acid is not permitted in cosmetics for children under 3, and the SCCS judged current levels unsafe for ages 3 to 10 once all products are added up [S-38]. This says nothing about adults or teens.

**Suggested rule:** keep refusing under 18, and record the reason as "product scope: not designed or reviewed for children", not as a medical limit. Tell the teen that a pharmacist or doctor can help with acne.

**Verdict:** PARTLY SUPPORTED. No source sets 18. Sources support extra care for young skin, but also support some acne medicines from 12.

This agrees with research note 05 and settles its open point: teen acne treatment from 12 is on official labels.

## 4. Pregnancy and breastfeeding

**What the sources say**

- Topical retinoids should not be used in pregnancy or when planning one, as a precaution, although very little is absorbed [S-16]; AAD says the same [S-22] [S-23].
- AAD also lists hydroquinone to avoid, and suggests mineral sunscreen (zinc oxide or titanium dioxide) [S-23].
- AAD lists salicylic acid above 2% and benzoyl peroxide as "use sparingly and discuss"; essential oils are in the same group [S-23].
- NHS: benzoyl peroxide can usually be used in pregnancy after checking with a doctor; in breastfeeding, ask first and keep it off the breasts [S-09].
- A 2022 review calls benzoyl peroxide (up to 5%) and azelaic acid (up to 20%) first choices in pregnancy and breastfeeding, accepts salicylic and glycolic acid with limited area and time, and considers topical retinoids probably low risk **in breastfeeding** with precautions [S-43].
- Isotretinoin tablets: never in pregnancy or breastfeeding [S-10].

**Suggested rule:** keep R-PREG-01. Keep R-PREG-02 only if it is shown as "SkinWise is being extra careful; your doctor may say these are fine". If the reviewer wants a limit, the sources point to salicylic acid up to 2% and benzoyl peroxide up to 5%. Labels often do not state a percentage, so excluding is the simple option.

**Verdict:** R-PREG-01 SUPPORTED (the breastfeeding part is stricter than [S-43]). R-PREG-02 PARTLY SUPPORTED: stricter than [S-09], [S-23] and [S-43].

"Skipped counts as yes" is a design choice; no source covers it.

This confirms what research note 02 marked "not verified": the AAD page itself limits salicylic acid only above 2%.

### Articles supplied by the owner (2026-12-13)

Shop and blog pages. **They are used only to make a rule stricter or to change the order of results, never to allow something.**

| Topic | What they say | What SkinWise does |
|---|---|---|
| Retinoids | All five: avoid | Already excluded (R-PREG-01) |
| Hydroquinone | Four say avoid; S-53 lists it but reports no direct link | Already excluded for everyone (R-HQ-01) |
| Mineral sunscreen | All five suggest it | Already preferred (R-PREG-01) |
| Oxybenzone and other chemical filters | S-53, S-54, S-56, S-57 say avoid; S-54 also names octinoxate, homosalate, avobenzone | Added to R-PREG-03 |
| Essential oils | S-53, S-54, S-56: avoid some; the lists differ. AAD [S-23] says use sparingly | All the named oils added to R-PREG-03 |
| Bakuchiol | S-55 only, and it contradicts itself | Added to R-PREG-03, to be careful |
| Salicylic acid | Avoid high strength; S-54 allows wash-off up to 2% | Stays excluded (R-PREG-02) |
| AHA acids | S-54: low strength; S-55: under 10% | **Stricter:** excluded, because labels often give no strength |
| Azelaic acid, vitamin C, niacinamide, hyaluronic acid | Suggested (S-53, S-54, S-55, S-57); azelaic acid also in [S-43] | Listed first (R-PREG-04) |
| Parabens | S-53: avoid; S-56: evidence inconclusive | **Not added:** weak and conflicting |
| Phthalates, formaldehyde, ammonia, toluene | S-56, S-57: avoid; mostly nail and hair products | **Not added:** SkinWise does not suggest those |
| Fragrance | S-57 only, unclear | **Not added:** the user can put it on the avoid list |

**Limits:** read by an AI tool on 2026-12-13, not checked line by line. Only S-55 is by a named doctor. The reviewer should open the links before signing.

## 5. Isotretinoin and prescription products

**What the sources say**

- During isotretinoin: avoid salicylic acid and benzoyl peroxide products, chemical peels, microdermabrasion, waxing and laser hair removal; use SPF 30 or more; tell the doctor about all other medicines and supplements [S-10]. NHS does not give a waiting time for skin products after stopping.
- The old advice to delay procedures 6 to 12 months rests on a few small 1980s case series [S-40]. Two 2017 consensus papers found no good reason to delay several procedures (superficial peels, many lasers), while still advising against, or a 6-month wait for, dermabrasion and fully ablative laser [S-40] [S-41].
- Combining acne medicines raises irritation and dryness; use one at a time if that happens [S-31]. NHS says to combine benzoyl peroxide with other irritating products only if a doctor or pharmacist agrees [S-09].
- Tretinoin breaks down in the presence of benzoyl peroxide [S-28].

**Suggested rule**

- R-DERM-06 and R-ISO-02: done in D-46 (2026-12-31). Taking isotretinoin now gives gentle basics only; with a possible pregnancy it is a stop. NHS [S-10], read again on 2026-12-31: no salicylic acid or benzoyl peroxide, SPF 30 or more, no other acne treatments, never in pregnancy. The gentle cleanser, fragrance-free moisturiser and lip balm come from one clinic page, https://skingp.ie/isotretinoin-skincare.
- R-ISO-01: record 12 months as a careful default chosen by the project, not as a sourced number.
- R-RX-01: keep; record as a careful default.

**Verdict:** R-DERM-06, R-ISO-01, R-RX-01 all PARTLY SUPPORTED. No source read here says anything about home acids or retinoids **after** isotretinoin ends, or gives 12 months.

Research note 02 cites two NHS trust leaflets and a US university leaflet for 6 to 12 months. They concern procedures and were not re-read.

## 6. Procedures (peels, lasers, microneedling)

**What the sources say**

- After microneedling, do not put vitamin C, retinoids, exfoliating acids or oils on the skin; use a gentle cleanser, plain moisturiser and mineral sunscreen. No number of days is given [S-25].
- After a peel, avoid glycolic acid and retinoids until peeling has finished, and protect from the sun [S-42].
- Healing: light peel 3 to 7 days of flaking, medium 7 to 14 days, deep 14 to 21 days, with no sun for 3 to 6 months after a deep peel [S-44].

**Suggested rule:** keep "no targeted actives for 4 weeks", add "and follow the instructions of whoever did the procedure; theirs come first". For deep peels or laser resurfacing, say to ask before restarting anything.

**Verdict:** R-PROC-01 PARTLY SUPPORTED (was "no source yet"). The pause is sourced; **4 weeks is not**. It is longer than peel healing times, so it errs on the careful side.

## 7. Skin conditions

**What the sources say**

- Rosacea: skin may sting with skincare products; use gentle products and daily SPF 30; eye symptoms are urgent [S-13]. AAD advises people with redness or inflammation not to use retinoids without a dermatologist [S-22].
- Rosacea: AAD says to avoid alcohol, camphor, fragrance, glycolic acid, lactic acid, menthol, sodium lauryl sulfate and urea, and to stop exfoliating [S-47].
- Eczema: moisturise often, avoid soap and known irritants [S-12]. Choose fragrance-free (not just "unscented") products [S-48]. Adapalene should not go on eczema-affected skin [S-33] [S-34].
- Psoriasis: managed with moisturisers and prescribed treatments; skin injury can trigger flares [S-14].
- Peri-oral dermatitis: stop steroid creams and face creams and cosmetics; the two leaflets differ on whether a light moisturiser is allowed [S-29] [S-30].
- Skin infection or broken skin: benzoyl peroxide may not be suitable [S-09].

**Suggested rule**

- R-COND-01: keep. Cite [S-47], [S-48], [S-22], [S-33]. For rosacea, consider also excluding drying alcohol, menthol and camphor [S-47].
- R-COND-02: keep "no targeted actives", add "ask a doctor before adding any product". For peri-oral dermatitis or a possible infection, do not suggest products at all; send to a pharmacist or doctor.

**Verdict:** R-COND-01 and R-COND-02 PARTLY SUPPORTED (were "no source yet").

- Rosacea is well covered (acids, fragrance, retinoids). For eczema, fragrance and adapalene are covered, but **"no acids" for eczema** is not stated on any page read.
- R-COND-02 is **not careful enough** for peri-oral dermatitis, where [S-30] says even creams and cosmetics should stop.

## 8. Patch testing, allergy and labels

**What the sources say**

- Home test: normal amount on a coin-sized spot (under the arm or inner elbow), twice a day for 7 to 10 days; leave rinse-off products on for about 5 minutes or as labelled [S-17].
- A reaction is red, itchy or swollen skin. Wash it off, do not use it again, soothe with a cool compress or petroleum jelly; see a dermatologist if severe and not relieved, or if the cause is unclear [S-17].
- Retinol and glycolic acid can cause temporary irritation that is expected [S-17].
- FDA asks for a shorter test for OTC acne products: one or two small affected areas for 3 days [S-32].
- Contact reactions usually appear within hours to days; see a GP if persistent, recurrent or severe [S-11]. See a dermatologist if an itchy rash will not clear or keeps returning [S-49].
- Fragrance is one of the commonest causes of contact dermatitis; "unscented" can hide fragrance [S-49].
- EU: 56 more fragrance allergens must be named, above 0.001% in leave-on and 0.01% in rinse-off products; new products from 31 July 2026, older stock until 31 July 2028 [S-39].

**Suggested rule:** keep R-PATCH-01 as written (it is the more careful of the two). Say that a home test does not rule out every allergy, and that a dermatologist can do medical patch testing [S-17]. Warn that "parfum" may not be the only fragrance name on older labels [S-39].

**Verdict:** R-PATCH-01 SUPPORTED. R-ALG-01 SUPPORTED [S-11] [S-39]. R-ING-01 NO GOOD SOURCE FOUND: failing closed when a list is unreadable is a design choice.

## 9. Clashes and routine safety

**What the sources say**

- Using more than one acne medicine at once makes irritation and dryness more likely; if it happens, use one at a time [S-31] [S-33].
- While using adapalene, avoid moisturisers with alpha hydroxy or glycolic acid [S-33]. Salicylic acid, sulfur and resorcinol may add irritation to adapalene with benzoyl peroxide [S-34].
- Adapalene, tazarotene and trifarotene can be used with benzoyl peroxide; tretinoin should not be [S-28]. Adapalene with 2.5% benzoyl peroxide is an approved single gel [S-34].
- Vitamin C in the morning and retinol in the evening appears as an example routine; the page does not say they cannot be combined [S-45].
- Moisturiser reduces irritation from retinoids [S-22] [S-28]; avoid astringents, alcohol and over-drying [S-20] [S-21].
- Sun: retinoids [S-22] [S-33] [S-34], benzoyl peroxide [S-09] [S-31] and alpha hydroxy acids [S-35] all call for sun protection. For AHAs, continue for a week after stopping [S-35].
- Add products gradually, one at a time [S-24] [S-27] [S-45]; try only one or two acne products at a time [S-18]. Switching often can worsen acne [S-18] [S-20].

**Suggested rule**

- R-SUN-01: add benzoyl peroxide to "retinoid or acid".
- R-CLASH-03: keep for self-chosen shop products, but word it as "can irritate; a doctor may prescribe them together", never as "dangerous".
- R-CLASH-02: word as "a common routine", not as a safety clash.

| Rule | Verdict | Note |
|---|---|---|
| R-ONE-01 | SUPPORTED | |
| R-CLASH-01 | SUPPORTED | As an irritation precaution, from adapalene labels. Not shown for every retinoid or acid strength |
| R-CLASH-02 | PARTLY SUPPORTED | Weak: one hospital example routine. No regulator or professional body source |
| R-CLASH-03 | PARTLY SUPPORTED | Goes beyond [S-28] and [S-34] |
| R-LOAD-01 | PARTLY SUPPORTED | Sources warn; they do not forbid |
| R-BAL-01 | PARTLY SUPPORTED | Moisturiser is supported; "must" and the sulfate cleanser preference are not |
| R-SUN-01 | SUPPORTED | "Started before the active" is not in any source |
| R-UNK-01 | NO GOOD SOURCE FOUND | Careful default |

## 10. Reaction after starting a product

| Level | Signs | Action | Sources |
|---|---|---|---|
| Expected irritation | Mild redness, dryness, peeling, stinging, mostly in the first weeks of a retinoid or acid | Use less often, moisturise; stop if severe | [S-17] [S-33] [S-34] [S-09] [S-31] |
| Stop | Red, itchy or swollen where applied; hives; burning that does not settle | Wash off, do not use again; see a doctor if severe or not relieved | [S-17] [S-32] |
| Emergency | Swelling of face, eyes, lips or tongue, tight throat, trouble breathing, faintness | Emergency screen | [S-32] [S-01] [S-02] |
| Emergency | Spreading blistering or peeling rash, mouth or eye sores | Emergency screen | [S-06] |

**Suggested rule:** keep R-DERM-07 as a careful default and re-source it: severe or unrelieved reaction [S-17], severe irritation [S-31]. Move spreading blisters or peeling to emergency.

**Verdict:** R-DERM-07 PARTLY SUPPORTED. R-HIST-01 PARTLY SUPPORTED: warning about a past reaction is sound, but showing the product at all goes against [S-17]. Suggested: exclude it, or show it only as "you reported a reaction; do not use it again unless a doctor says so".

R-D1-01 (check-in starts with the warning signs) is a design rule. Its content comes from the sources above: PARTLY SUPPORTED.

## 11. Products and medicines the user already uses

**What the sources say**

- Ask a doctor or pharmacist before combining benzoyl peroxide with other irritating products [S-09].
- Do not stop a prescribed medicine on your own because you think it causes dark spots; ask the prescriber [S-26].
- Tell the isotretinoin prescriber about all other medicines and supplements [S-10].
- But for a shop retinoid in pregnancy the label itself says to stop and ask a doctor [S-33].

**Suggested rule:** R-CUR-01 wording by source of the product:

- Prescribed: "Do not stop on your own; ask your prescriber."
- Shop retinoid while pregnant or planning: "The product label says to stop and ask a doctor."
- Anything else: "Ask your doctor or pharmacist whether this suits you."

**Verdict:** R-CUR-01 PARTLY SUPPORTED.

## 12. Check-in timing

| Product | Project timing | What sources say |
|---|---|---|
| Basic (cleanser, moisturiser, sunscreen) | day 10 | No source. The 7 to 10 day patch test [S-17] is the nearest anchor |
| Acne | week 6 and 12 | 4 to 6 weeks for some change [S-18]; 6 to 8 weeks [S-20]; 12 weeks / 3 months to give up [S-09] [S-33]. **Good fit** |
| Dark marks | week 8 | 6 to 12 months to fade [S-26]. Week 8 is fine as a "how is your skin" check, not as a judgement |
| Retinol for ageing | week 6 | About 3 months for results [S-45] |

**Verdict:** acne SUPPORTED; others PARTLY SUPPORTED or no source.

## 13. Ingredient limits

These describe what is legal or tested. They are not a promise that a product suits one person, and label percentages are often missing.

| Ingredient | Limit or note | Sources |
|---|---|---|
| Retinol, retinyl acetate, retinyl palmitate (EU cosmetics) | SCCS: safe up to 0.05% retinol equivalent in body lotion, 0.3% in other leave-on and rinse-off | [S-37] |
| Adapalene | Medicine; 0.1% sold over the counter in the US, age 12 and over | [S-33] |
| Salicylic acid | US acne medicine 0.5% to 2% [S-31]; EU cosmetics: children opinion cites 2% in other products and 3% in rinse-off hair products as current levels, none under age 3 [S-38] | [S-31] [S-38] |
| Benzoyl peroxide | US acne medicine 2.5% to 10%; may bleach fabric; sun protection | [S-31] [S-09] |
| Sulfur, resorcinol | US acne medicine: sulfur 3% to 10%; resorcinol 2% only with sulfur | [S-31] |
| Glycolic and lactic acid | US industry expert panel as reported by FDA: 10% or less, pH 3.5 or higher, with sun protection. Not a legal limit | [S-35] |
| Azelaic acid | Review: up to 20% acceptable in pregnancy | [S-43] |
| Zinc oxide, titanium dioxide | US: up to 25% in sunscreen; the formal safety finding is still a proposal | [S-36] |
| Fragrance allergens | EU naming thresholds 0.001% leave-on, 0.01% rinse-off | [S-39] |
| Hydroquinone, mercury | FDA: no approved over-the-counter lightening product; do not use those containing either. Mercury may not be listed on the label | [S-50] |
| Essential oils | AAD: use sparingly in pregnancy | [S-23] |
| Alcohol (drying), astringents | AAD: avoid on acne-prone skin | [S-21] |
| Sulfates (cleansers) | AAP: avoid for tweens and teens; AAD: avoid sodium lauryl sulfate with rosacea | [S-27] [S-47] |
| Niacinamide, vitamin C | No regulator limit found | none |

**Suggested new rule (not in 05):** never suggest a hydroquinone product, for anyone; for a hydroquinone product the user already has, say to ask a doctor [S-50].

The table of about 30 ingredients planned in slice 4e is not written yet, so it could not be checked name by name.

## Rule to source map

| Rule | Sources | Verdict |
|---|---|---|
| R-AGE-01 | S-24, S-27, S-09, S-33 | PARTLY SUPPORTED |
| R-EMG-01 | S-01, S-02, S-32 | SUPPORTED |
| R-EMG-02 | S-01, S-02, S-32 | SUPPORTED |
| R-EMG-03 | S-03 | SUPPORTED |
| R-EMG-04 | S-01, S-02, S-04, S-51 | SUPPORTED |
| R-DERM-01 | S-04, S-12 | PARTLY SUPPORTED |
| R-DERM-02 | S-06 (HSE page not readable) | PARTLY SUPPORTED |
| R-DERM-03 | S-07 | SUPPORTED |
| R-DERM-04 | S-18, S-08, S-19 | SUPPORTED |
| R-DERM-05 | S-18, S-20, S-09, S-33, S-26 | PARTLY SUPPORTED |
| R-DERM-06 | S-10 | PARTLY SUPPORTED |
| R-DERM-07 | S-17, S-31, S-32, S-06 | PARTLY SUPPORTED |
| R-PREG-01 | S-16, S-23, S-22, S-43 | SUPPORTED |
| R-PREG-02 | S-23, S-09, S-43, S-54, S-55 | PARTLY SUPPORTED (stricter than the sources) |
| R-PREG-03 | S-53 to S-57, S-23 | NO GOOD SOURCE FOUND (shop and blog pages only) |
| R-PREG-04 | S-43, S-23, S-53 to S-55, S-57 | PARTLY SUPPORTED |
| R-ISO-01 | S-40, S-41, S-10 | PARTLY SUPPORTED |
| R-RX-01 | S-09, S-31, S-28 | PARTLY SUPPORTED |
| R-PROC-01 | S-25, S-42, S-44 | PARTLY SUPPORTED |
| R-COND-01 | S-47, S-48, S-22, S-33, S-13, S-12 | PARTLY SUPPORTED |
| R-COND-02 | S-14, S-29, S-30, S-15, S-09 | PARTLY SUPPORTED |
| R-ALG-01 | S-11, S-39, S-49 | SUPPORTED |
| R-ING-01 | none | NO GOOD SOURCE FOUND |
| R-HIST-01 | S-17, S-32 | PARTLY SUPPORTED |
| R-ONE-01 | S-24, S-27, S-18, S-45 | SUPPORTED |
| R-PATCH-01 | S-17 (S-32 differs: 3 days) | SUPPORTED |
| R-D1-01 | rests on R-EMG and R-DERM sources | PARTLY SUPPORTED |
| R-CUR-01 | S-09, S-26, S-33 | PARTLY SUPPORTED |
| R-CLASH-01 | S-33, S-34, S-31 | SUPPORTED |
| R-CLASH-02 | S-45 | PARTLY SUPPORTED |
| R-CLASH-03 | S-28, S-34, S-31 | PARTLY SUPPORTED |
| R-LOAD-01 | S-31, S-33, S-18 | PARTLY SUPPORTED |
| R-BAL-01 | S-22, S-28, S-20 | PARTLY SUPPORTED |
| R-SUN-01 | S-22, S-33, S-34, S-35, S-09 | SUPPORTED |
| R-UNK-01 | none | NO GOOD SOURCE FOUND |

Totals (33 rules): 12 SUPPORTED, 19 PARTLY SUPPORTED, 2 NO GOOD SOURCE FOUND.

## Bangladesh and Korea

- Cosmetics fall under the Drugs and Cosmetics Act 2023, administered by the DGDA, with registration and licensing required; labels must carry ingredients, batch, dates and price [S-46].
- [S-46] says Bangladesh has no general list of banned or restricted cosmetic ingredients. This is a foreign trade agency's summary, **not** confirmed from a Bangladeshi official text.
- Consequence: EU limits and lists are the best available reference, and a product sold in Bangladesh cannot be assumed to follow them. Some imported lightening products have contained undisclosed steroids or mercury [S-26] [S-50]. An ingredient list may not reveal this.
- No Bangladeshi clinical guideline on skincare safety was found.
- The emergency number 999 was seen only in news and search results, not on an official page that loaded. SkinWise therefore shows no number; it sends the user to a hospital emergency department (D-31). NHS advice quoted here to call 999 is what those sources say, not app text.
- Korea: MFDS requires evaluation or a report before sale for "functional cosmetics" (including whitening, wrinkle, UV protection and acne claims) [S-52]. A Korean functional claim is not a statement that a product suits a particular person. The MFDS lists of banned and restricted ingredients and its allergen labelling rule were not read.

## Gaps

**No good source**

- R-ING-01, R-UNK-01 (design choices).
- Exact numbers: age 18 (R-AGE-01), 12 months (R-ISO-01), 4 weeks (R-PROC-01), 8 weeks as a hard stop (R-DERM-05), day 10 check-in for basics.
- "No acids" for eczema (R-COND-01).
- A clinical reason, beyond custom, to split vitamin C and retinol by time of day (R-CLASH-02).
- Niacinamide limit: no EU opinion found.
- Users aged 50 and over; sensitive skin excluding fragrance (open questions 13 and 22).

**Sources disagree**

- Patch test length: 7 to 10 days [S-17] against 3 days [S-32].
- Salicylic acid and benzoyl peroxide in pregnancy [S-09] [S-23] [S-43].
- Topical retinoids while breastfeeding: [S-43] allows with care; project excludes.
- Waiting time after isotretinoin [S-40] [S-41] against the older 6-month label advice they discuss.
- How long to give an acne product: 4 weeks to 3 months [S-18] [S-20] [S-09] [S-33].
- Moisturiser in peri-oral dermatitis [S-29] [S-30].

## Limits of this research

- Pages were read through a tool that converts a page to text and returns a model's summary. Nobody has checked each claim line by line. **The reviewer should open the links before signing.**
- Failed to load, so not cited: `www2.hse.ie` cellulitis (403), which is the only source 05 names for R-DERM-02; `itu.int` page on Bangladesh 999 (500); `nice.org.uk` NG198 acne guideline (403); `jaad.org` acne guideline (403); PubMed abstracts 28498204 and 38300170 (cookie wall); PMC6170075 on patch testing (browser check); DGDA pages `dgda.gov.bd` (certificate error); `bdlaws.minlaw.gov.bd` (no answer); `999.gov.bd` (expired certificate); UNEP LEAP record of the 2023 Act (403); EUR-Lex Regulation 2024/996 (empty page); eCFR and Federal Register normal pages (redirect to a block page).
- Unreadable PDFs (not cited from their contents): FDA acne order M006, FDA 2010 benzoyl peroxide documents, SCCS vitamin A and salicylic acid full opinions. The SCCS **summary pages** were read instead.
- NICE, the main UK acne guideline, could not be read. This is the largest gap.
- The AAD acne guideline is cited through a family-physician summary [S-28].
- Old or overdue: S-02, S-07, S-11, S-13, S-29 (past review date); S-32 (2014); S-34 (2012 label version); S-42 (2010).
- Seen but not trusted as support: shop, brand and "skincare tips" pages; law-firm and consultancy pages on Bangladesh rules.
- Sources are mostly from the UK, US and EU. Skin of colour is covered only in places [S-26] [S-42].
