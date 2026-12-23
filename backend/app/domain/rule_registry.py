"""Rules that are not part of the safety check: routine, product, history and use rules (D-12).

The safety-check rules (stops and cautions) are in safety_rules.py. DRAFT: nothing here is
medically signed off; the wording of `message` is draft as well.
"""

from dataclasses import dataclass
from datetime import date

AAD_TEST = (
    "AAD testing products https://www.aad.org/public/everyday-care/skin-care-secrets/"
    "prevent-skin-problems/test-skin-care-products"
)
AAD_RETINOID = (
    "AAD retinoids https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/"
    "retinoid-retinol"
)


@dataclass(frozen=True)
class RegisteredRule:
    id: str
    message: str  # DRAFT wording shown to the user
    source: str
    blocking: bool = False  # SkinWise never suggests a routine that breaks it
    signed_on: date | None = None


_RULES: tuple[RegisteredRule, ...] = (
    RegisteredRule(
        "R-CLASH-01",
        "A retinoid together with an exfoliating or salicylic acid can irritate the skin.",
        "US adapalene label https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
        "0739d631-171b-42a8-bd55-0022b8df2d8a (irritation precaution)",
        blocking=True,
    ),
    RegisteredRule(
        "R-CLASH-02",
        "Vitamin C and a retinoid fit together only as vitamin C in the morning and the "
        "retinoid in the evening.",
        "Flowchart C6; partly Cleveland Clinic https://health.clevelandclinic.org/"
        "anti-aging-skin-care",
        blocking=True,
    ),
    RegisteredRule(
        "R-CLASH-03",
        "Benzoyl peroxide and a retinoid should not be used at the same time of day.",
        "Careful default, partly AAD guideline summary https://www.aafp.org/afp/2025/1100/"
        "practice-guidelines-acne-management",
        blocking=True,
    ),
    RegisteredRule(
        "R-LOAD-01",
        "More than one strong active (retinoid, acid or benzoyl peroxide) at the same time of "
        "day is too much at once.",
        "Partly: FDA acne rules https://www.ecfr.gov/api/renderer/v1/content/enhanced/current/"
        "title-21?part=333&subpart=D",
        blocking=True,
    ),
    RegisteredRule(
        "R-BAL-01",
        "A drying product (salicylic acid, benzoyl peroxide or a strong cleanser) needs a "
        "moisturiser in the routine.",
        f"Partly: {AAD_RETINOID}",
    ),
    RegisteredRule(
        "R-SUN-01",
        "A retinoid or an acid needs a sunscreen in the morning.",
        f"{AAD_RETINOID}; FDA alpha hydroxy acids https://www.fda.gov/cosmetics/"
        "cosmetic-ingredients/alpha-hydroxy-acids",
    ),
    RegisteredRule(
        "R-UNK-01",
        "We could not read the ingredients of this product, so the check is incomplete and no "
        "product with a strong active is suggested.",
        "Careful default",
    ),
    RegisteredRule(
        "R-CUR-01",
        "Ask your doctor or pharmacist whether this product suits you.",
        "Owner decision D-24",
    ),
    RegisteredRule(
        "R-ALG-01",
        "It contains an ingredient on your avoid list.",
        "User statement; NHS contact dermatitis https://www.nhs.uk/conditions/contact-dermatitis/",
    ),
    RegisteredRule(
        "R-ING-01",
        "It has no readable, current ingredient list.",
        "Flowchart C6; design choice",
    ),
    RegisteredRule(
        "R-HQ-01",
        "It contains hydroquinone, which SkinWise never suggests.",
        "FDA warning https://www.fda.gov/consumers/health-fraud-scams/"
        "fda-warns-consumers-skin-products-containing-mercury-andor-hydroquinone; D-26",
    ),
    RegisteredRule(
        "R-HIST-01",
        "You reported a reaction to this product before.",
        f"{AAD_TEST}; owner decision D-26",
    ),
    RegisteredRule(
        "R-ONE-01",
        "Start one new product at a time.",
        "Flowchart; AAD https://www.aad.org/public/diseases/acne/DIY/wont-clear",
    ),
    RegisteredRule(
        "R-PATCH-01",
        "Patch test twice a day for 7 to 10 days on a coin-sized spot on the inner arm or "
        "elbow before using it on your face.",
        AAD_TEST,
    ),
    RegisteredRule(
        "R-D1-01",
        "Warning signs are asked first at check-in and listed above the reaction chat.",
        "Flowchart; owner decision D-22",
    ),
)

REGISTERED: dict[str, RegisteredRule] = {rule.id: rule for rule in _RULES}
