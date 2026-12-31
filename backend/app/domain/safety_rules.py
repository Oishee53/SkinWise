"""Every safety rule of the safety check: id, source, sign-off, effect (D-12).

DRAFT: no rule is medically signed off yet (`signed_on` is empty). The wording of `message` is
draft as well. Change a rule, a source or a message only together with RULES_VERSION: the gate
refuses an assessment made under a different version.

Not here: R-AGE-01 (age_rule.py), and the routine, product, history and use rules
(rule_registry.py). R-DERM-07 (a reaction to a product) is asked only after a stop from a
reaction or a check-in, and in the reaction chat.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

# Re-exported: earlier slices import these names from here.
from app.domain.safety_answers import Answer as Answer
from app.domain.safety_answers import Condition as Condition
from app.domain.safety_answers import ConditionsAnswer as ConditionsAnswer
from app.domain.safety_answers import HealthAnswers as HealthAnswers
from app.domain.safety_answers import MissingAnswers as MissingAnswers
from app.domain.safety_answers import SkipNotAllowed as SkipNotAllowed
from app.domain.safety_answers import WarningSign as WarningSign
from app.domain.safety_outcome import (
    EMPTY_EXCLUSIONS,
    Exclusions,
    IngredientTag,
    Outcome,
    strongest,
)

RULES_VERSION = "2026-12-31"

GENTLE_NOTE = (
    "Keep it gentle: a cleanser, a moisturiser, a sunscreen with SPF 30 or more and a lip balm. "
    "Ask the doctor who prescribed isotretinoin before you add anything else."
)
PREGNANCY_NOTE = (
    "Ask your doctor before using a new product if you are pregnant, breastfeeding or trying"
)


@dataclass(frozen=True)
class Rule:
    id: str
    outcome: Outcome
    message: str  # DRAFT wording shown to the user
    source: str
    signed_on: date | None = None  # medical sign-off date; empty until the reviewer signs
    effect: Exclusions = EMPTY_EXCLUSIONS  # caution rules only


def _stop(rule_id: str, outcome: Outcome, message: str, source: str) -> Rule:
    return Rule(rule_id, outcome, message, source)


def _caution(rule_id: str, message: str, source: str, effect: Exclusions) -> Rule:
    return Rule(rule_id, Outcome.PROCEED_WITH_CAUTION, message, source, effect=effect)


NHS = "https://www.nhs.uk/conditions"
AAD = "https://www.aad.org/public"
_E, _D = Outcome.EMERGENCY, Outcome.SEE_DERMATOLOGIST
_T = IngredientTag

RULES: tuple[Rule, ...] = (
    _stop(
        "R-EMG-01",
        _E,
        "Swelling of the face, lips, mouth, tongue or throat, a tight throat, or trouble "
        "swallowing can be an emergency.",
        f"NHS angioedema {NHS}/angioedema/; NHS anaphylaxis {NHS}/anaphylaxis/",
    ),
    _stop(
        "R-EMG-02",
        _E,
        "Trouble breathing, or blue, grey or pale lips or skin, can be an emergency.",
        f"NHS anaphylaxis {NHS}/anaphylaxis/",
    ),
    _stop(
        "R-EMG-03",
        _E,
        "An eye injury, or something harmful in the eye, needs emergency care.",
        f"NHS eye injuries {NHS}/eye-injuries/",
    ),
    _stop(
        "R-EMG-04",
        _E,
        "Feeling faint, dizzy or confused together with swelling or a skin infection can be "
        "an emergency.",
        "nidirect angioedema https://www.nidirect.gov.uk/conditions/angioedema; "
        f"NHS cellulitis {NHS}/cellulitis/",
    ),
    _stop(
        "R-EMG-05",
        _E,
        "A spreading rash with blisters or peeling skin, or with sores in the mouth or eyes, "
        "can be an emergency.",
        f"NHS Stevens-Johnson syndrome {NHS}/stevens-johnson-syndrome/",
    ),
    _stop(
        "R-EMG-06",
        _E,
        "A rash that does not fade when pressed can be an emergency.",
        f"NHS sepsis {NHS}/sepsis/",
    ),
    _stop(
        "R-EMG-07",
        _E,
        "Painful hot swollen skin or pus, together with a very high temperature or shivering, "
        "can be an emergency.",
        f"NHS cellulitis {NHS}/cellulitis/",
    ),
    _stop(
        "R-DERM-01",
        _D,
        "Painful hot swelling, pus, golden crusted sores or fever needs a doctor soon.",
        f"NHS cellulitis {NHS}/cellulitis/; NHS impetigo {NHS}/impetigo/ (partly)",
    ),
    _stop(
        "R-DERM-02",
        _D,
        "A rash that is spreading fast needs a doctor soon.",
        f"Partly: NHS Stevens-Johnson syndrome {NHS}/stevens-johnson-syndrome/",
    ),
    _stop(
        "R-DERM-03",
        _D,
        "A mole that changed, bleeds or is crusty, or a new mark that has not gone after a few "
        "weeks, should be checked by a doctor.",
        f"NHS moles {NHS}/moles/",
    ),
    _stop(
        "R-DERM-04",
        _D,
        "Deep painful spots (cysts or nodules) should be seen by a dermatologist.",
        f"AAD acne {AAD}/diseases/acne/DIY/wont-clear; NHS acne {NHS}/acne/",
    ),
    _stop(
        "R-DERM-05",
        _D,
        "Acne that is not better after 8 weeks of treatment should be seen by a dermatologist.",
        f"Partly: AAD {AAD}/diseases/acne/DIY/wont-clear. 8 weeks is a careful default",
    ),
    _stop(
        "R-DERM-06",
        _D,
        "You are taking isotretinoin and may be pregnant, breastfeeding or trying, or you skipped "
        "that question. Isotretinoin can seriously harm a baby: contact the doctor who prescribed "
        "it now. If this is not about you, go back and answer the pregnancy question.",
        "NHS isotretinoin https://www.nhs.uk/medicines/isotretinoin-roaccutane/",
    ),
    _stop(
        "R-DERM-08",
        _D,
        "A rash around the mouth, nose or eyes (perioral dermatitis) needs a doctor or "
        "pharmacist. SkinWise does not suggest products for it.",
        "PCDS leaflet https://www.pcds.org.uk/patient-info-leaflets/perioral-dermatitis; "
        "BAD leaflet https://www.skinhealthinfo.org.uk/condition/peri-oral-dermatitis",
    ),
    _stop(
        "R-DERM-07",
        _D,
        "After a product: blisters where it was applied, widespread redness, intense itching or "
        "severe pain needs a doctor soon. Wash the product off and stop using it.",
        "Partly: AAD testing products https://www.aad.org/public/everyday-care/skin-care-secrets/"
        "prevent-skin-problems/test-skin-care-products. The list of signs is a careful default",
    ),
    _caution(
        "R-PREG-01",
        "Pregnant, breastfeeding, trying, or no answer (we assume yes): no retinoids or "
        "hydroquinone, and mineral sunscreen first.",
        f"AAD pregnancy {AAD}/everyday-care/skin-care-secrets/routine/pregnancy-skin-care",
        Exclusions(
            excluded_tags=frozenset({_T.RETINOID, _T.HYDROQUINONE}),
            prefer_mineral_sunscreen=True,
        ),
    ),
    _caution(
        "R-PREG-02",
        "Also no salicylic acid, benzoyl peroxide or exfoliating acids, whatever the strength, "
        "because labels often do not state it.",
        "Careful default, stricter than NHS https://www.nhs.uk/medicines/benzoyl-peroxide/",
        Exclusions(
            excluded_tags=frozenset({_T.SALICYLIC_ACID, _T.BENZOYL_PEROXIDE, _T.EXFOLIATING_ACID})
        ),
    ),
    _caution(
        "R-PREG-03",
        "Also no ingredients on our pregnancy avoid list (some sunscreen filters, some plant "
        "oils and bakuchiol).",
        "Careful default from shop and blog articles (docs 09-safety-sources, S-53 to S-57), "
        "not from a health body",
        Exclusions(excluded_tags=frozenset({_T.PREGNANCY_AVOID})),
    ),
    _caution(
        "R-PREG-04",
        "Products with ingredients that are usually preferred in pregnancy come first.",
        "Azelaic acid review https://pmc.ncbi.nlm.nih.gov/articles/PMC9823189/; "
        "the others: shop and blog articles",
        Exclusions(prefer_pregnancy_preferred=True, notes=(PREGNANCY_NOTE,)),
    ),
    _caution(
        "R-ISO-01",
        "Isotretinoin finished less than 12 months ago (or no answer, we assume yes): no "
        "exfoliating acids or retinoids.",
        "Partly: JAMA Dermatology review https://jamanetwork.com/journals/jamadermatology/"
        "fullarticle/2632046. 12 months is a careful default",
        Exclusions(excluded_tags=frozenset({_T.EXFOLIATING_ACID, _T.SALICYLIC_ACID, _T.RETINOID})),
    ),
    _caution(
        "R-ISO-02",
        "You are taking isotretinoin, which makes skin dry and easy to irritate: gentle basics "
        "only.",
        "NHS isotretinoin https://www.nhs.uk/medicines/isotretinoin-roaccutane/ (no salicylic "
        "acid, benzoyl peroxide or other acne treatments; SPF 30 or more); SkinGP "
        "https://skingp.ie/isotretinoin-skincare (one clinic: gentle cleanser and moisturiser, no "
        "fragrance, acids or retinoids). Drying cleansers: careful default",
        Exclusions(
            excluded_tags=frozenset(
                {
                    _T.EXFOLIATING_ACID,
                    _T.SALICYLIC_ACID,
                    _T.RETINOID,
                    _T.BENZOYL_PEROXIDE,
                    _T.FRAGRANCE,
                    _T.DRYING_CLEANSING_AGENT,
                }
            ),
            no_targeted_actives=True,
            gentle_only=True,
            notes=(GENTLE_NOTE,),
        ),
    ),
    _caution(
        "R-RX-01",
        "You use a prescribed skin product (or gave no answer, we assume yes): basics only, "
        "no targeted actives.",
        "Careful default; partly NHS https://www.nhs.uk/medicines/benzoyl-peroxide/",
        Exclusions(
            no_targeted_actives=True,
            notes=("Ask your prescriber before using any new skin product.",),
        ),
    ),
    _caution(
        "R-PROC-01",
        "A skin procedure in the last 4 weeks (or no answer, we assume yes): no targeted actives.",
        "Partly: AAD microneedling https://www.aad.org/member/clinical-quality/clinical-care/"
        "emerging-diseases/viral-trends/microneedling; chemical peel review "
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC3047741/. 4 weeks is a careful default",
        Exclusions(no_targeted_actives=True),
    ),
    _caution(
        "R-COND-01",
        "Eczema or rosacea (or no answer, we assume yes): no acids or retinoids, and no fragrance.",
        f"Partly: AAD rosacea {AAD}/diseases/rosacea/triggers/tips; AAD eczema "
        f"{AAD}/diseases/eczema/types/atopic-dermatitis/atopic-dermatitis-coping",
        Exclusions(
            excluded_tags=frozenset(
                {_T.EXFOLIATING_ACID, _T.SALICYLIC_ACID, _T.RETINOID, _T.FRAGRANCE}
            )
        ),
    ),
    _caution(
        "R-COND-02",
        "Another known skin condition (or no answer, we assume yes): no targeted actives.",
        f"Careful default; partly NHS psoriasis {NHS}/psoriasis/",
        Exclusions(no_targeted_actives=True),
    ),
)

RULES_BY_ID: dict[str, Rule] = {rule.id: rule for rule in RULES}

# DRAFT wording. Shown with every SEE_DERMATOLOGIST result.
WHAT_TO_BRING: tuple[str, ...] = (
    "A list or photos of the skin products you use.",
    "When the problem started and how it has changed.",
    "Any medicines you take, including prescribed skin products.",
)
_ORDER = {rule.id: position for position, rule in enumerate(RULES)}

WARNING_SIGN_RULE: dict[WarningSign, str] = {
    WarningSign.FACE_SWELLING: "R-EMG-01",
    WarningSign.BREATHING: "R-EMG-02",
    WarningSign.EYE_INJURY: "R-EMG-03",
    WarningSign.FAINT_WITH_SWELLING: "R-EMG-04",
    WarningSign.BLISTERING_RASH: "R-EMG-05",
    WarningSign.NON_FADING_RASH: "R-EMG-06",
    WarningSign.HOT_SWOLLEN_WITH_FEVER: "R-EMG-07",
    WarningSign.PAINFUL_SWELLING_OR_FEVER: "R-DERM-01",
    WarningSign.FAST_SPREADING_RASH: "R-DERM-02",
    WarningSign.CHANGED_MOLE: "R-DERM-03",
    WarningSign.DEEP_PAINFUL_SPOTS: "R-DERM-04",
    WarningSign.ACNE_NOT_BETTER: "R-DERM-05",
}


@dataclass(frozen=True)
class Evaluation:
    outcome: Outcome
    rule_ids: tuple[str, ...]
    exclusions: Exclusions
    # True when some warning signs were not sent. Only a stop can come out of that.
    partial: bool = False


def _careful(answer: Answer) -> bool:
    """A yes, or a skip, which counts as yes (D-09)."""
    return answer is not Answer.NO


def _ordered(rule_ids: set[str]) -> tuple[str, ...]:
    return tuple(sorted(rule_ids, key=_ORDER.__getitem__))


def _caution_rule_ids(health: HealthAnswers) -> set[str]:
    fired: set[str] = set()
    if _careful(health.pregnant):
        fired |= {"R-PREG-01", "R-PREG-02", "R-PREG-03", "R-PREG-04"}
    if health.isotretinoin_now is Answer.YES:
        fired.add("R-ISO-02")  # leaves out all that R-ISO-01 does, and more
    elif _careful(health.isotretinoin_finished):
        fired.add("R-ISO-01")
    if _careful(health.prescription):
        fired.add("R-RX-01")
    if _careful(health.procedure):
        fired.add("R-PROC-01")
    conditions = health.conditions
    if conditions.skipped:
        fired |= {"R-COND-01", "R-COND-02"}
    else:
        if conditions.selected & {Condition.ECZEMA, Condition.ROSACEA}:
            fired.add("R-COND-01")
        if Condition.OTHER in conditions.selected:
            fired.add("R-COND-02")
    return fired


def caution_exclusions(health: HealthAnswers) -> tuple[tuple[str, ...], Exclusions]:
    """The caution rules a set of health answers fires, and what they exclude together."""
    rule_ids = _ordered(_caution_rule_ids(health))
    exclusions = EMPTY_EXCLUSIONS
    for rule_id in rule_ids:
        exclusions = exclusions.merged(RULES_BY_ID[rule_id].effect)
    return rule_ids, exclusions


def caution_skipped(health: HealthAnswers) -> frozenset[str]:
    """Caution rules that fired only because a question was skipped (worded "we assume yes")."""
    skipped: set[str] = set()
    if health.pregnant is Answer.SKIP:
        skipped |= {"R-PREG-01", "R-PREG-02", "R-PREG-03", "R-PREG-04"}
    if health.isotretinoin_finished is Answer.SKIP:
        skipped.add("R-ISO-01")
    if health.prescription is Answer.SKIP:
        skipped.add("R-RX-01")
    if health.procedure is Answer.SKIP:
        skipped.add("R-PROC-01")
    if health.conditions.skipped:
        skipped |= {"R-COND-01", "R-COND-02"}
    return frozenset(skipped)


def evaluate(
    warning_signs: Mapping[WarningSign, Answer],
    health: HealthAnswers | None,
    product_reaction: Answer | None = None,
    require_product_reaction: bool = False,
) -> Evaluation:
    """Runs every rule. The strongest outcome wins and a stop ends the check.

    A missing warning sign is an error, never "no". Without a "yes" a partial set is refused;
    with one it is still a stop. Skipping a warning sign, or "taking isotretinoin now", is
    refused. A skipped health question gives the careful result.
    """
    if Answer.SKIP in warning_signs.values() or product_reaction is Answer.SKIP:
        raise SkipNotAllowed("warning signs cannot be skipped")
    if health is not None and health.isotretinoin_now is Answer.SKIP:
        raise SkipNotAllowed("taking isotretinoin now cannot be skipped")

    fired = {
        WARNING_SIGN_RULE[sign] for sign, answer in warning_signs.items() if answer is Answer.YES
    }
    if health is not None:
        if health.isotretinoin_now is Answer.YES and _careful(health.pregnant):
            fired.add("R-DERM-06")
        if Condition.PERIORAL_DERMATITIS in health.conditions.selected:
            fired.add("R-DERM-08")
    if product_reaction is Answer.YES:
        fired.add("R-DERM-07")  # after a reaction or check-in stop (doc 03-inputs)
    complete = set(warning_signs) == set(WarningSign) and (
        product_reaction is not None or not require_product_reaction
    )

    if fired:
        outcome = strongest(RULES_BY_ID[rule_id].outcome for rule_id in fired)
        return Evaluation(outcome, _ordered(fired), EMPTY_EXCLUSIONS, partial=not complete)
    if not complete or health is None:
        raise MissingAnswers("every warning sign and every health question must be answered")

    caution, exclusions = caution_exclusions(health)
    outcome = Outcome.PROCEED_WITH_CAUTION if caution else Outcome.PROCEED
    return Evaluation(outcome, caution, exclusions)
