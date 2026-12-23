"""Reaction reports (D-14, D-22): fixed sets, the warning signs, fixed advice and the keyword
check on a typed message. DRAFT wording and keywords: the reviewer signs both."""

import re
from enum import StrEnum

from app.domain.safety_rules import RULES_BY_ID, WARNING_SIGN_RULE, WarningSign

PRODUCT_REACTION = "product_reaction"  # R-DERM-07, only in the chat, check-in and after a stop


class Symptom(StrEnum):
    STINGING = "stinging"
    REDNESS = "redness"
    ITCHING = "itching"
    BURNING = "burning"
    DRYNESS = "dryness"
    BREAKOUTS = "breakouts"


class Onset(StrEnum):
    MINUTES = "minutes"
    HOURS = "hours"
    DAYS = "days"


# Every sign the reaction screen lists above the box (R-D1-01), with its rule.
REACTION_SIGN_RULE: dict[str, str] = {
    **{sign.value: rule_id for sign, rule_id in WARNING_SIGN_RULE.items()},
    PRODUCT_REACTION: "R-DERM-07",
}

REACTION_SIGN_LABEL: dict[str, str] = {
    WarningSign.FACE_SWELLING.value: "Swelling of the face, lips, mouth, tongue or throat",
    WarningSign.BREATHING.value: "Trouble breathing, or blue, grey or pale lips",
    WarningSign.EYE_INJURY.value: "Product or injury in the eye",
    WarningSign.FAINT_WITH_SWELLING.value: "Feeling faint, dizzy or confused",
    WarningSign.BLISTERING_RASH.value: "Spreading rash with blisters, peeling or mouth sores",
    WarningSign.NON_FADING_RASH.value: "A rash that does not fade when pressed",
    WarningSign.HOT_SWOLLEN_WITH_FEVER.value: "Hot swollen skin with a high temperature",
    WarningSign.PAINFUL_SWELLING_OR_FEVER.value: "Painful hot swelling, pus or golden crusts",
    WarningSign.FAST_SPREADING_RASH.value: "A rash that is spreading fast",
    WarningSign.CHANGED_MOLE.value: "A mole that changed, bleeds or is crusty",
    WarningSign.DEEP_PAINFUL_SPOTS.value: "Deep painful spots",
    WarningSign.ACNE_NOT_BETTER.value: "Acne not better after 8 weeks of treatment",
    PRODUCT_REACTION: "Blisters where applied, widespread redness, intense itching or severe pain",
}

ADVICE: tuple[str, ...] = (
    "Wash the product off and stop using it.",
    "A cool compress or petroleum jelly may soothe the skin.",
    "See a dermatologist if it is severe or not getting better.",
    "Keep a basic routine, and add products back one at a time with a patch test.",
)

NOT_A_DIAGNOSIS = "This is not a diagnosis."

# DRAFT keyword list (slice 6c). A hit asks the explicit yes/no question; it can never clear a
# flag, so "no swelling" still asks.
KEYWORDS: dict[str, tuple[str, ...]] = {
    WarningSign.FACE_SWELLING.value: (
        "swell",
        "swollen",
        "puffy lip",
        "tight throat",
        "throat tight",
        "throat is closing",
        "trouble swallowing",
        "hard to swallow",
        "tongue",
    ),
    WarningSign.BREATHING.value: (
        "breath",
        "breathing",
        "wheez",
        "blue lips",
        "lips are blue",
        "grey lips",
        "pale lips",
        "choking",
    ),
    WarningSign.EYE_INJURY.value: ("in my eye", "in the eye", "eye hurts", "eye pain", "eyes burn"),
    WarningSign.FAINT_WITH_SWELLING.value: (
        "faint",
        "dizzy",
        "confused",
        "passed out",
        "pass out",
        "collapsed",
    ),
    WarningSign.BLISTERING_RASH.value: (
        "blister",
        "peeling",
        "skin is coming off",
        "mouth sore",
        "sores in my mouth",
        "eye sore",
        "sores in my eye",
    ),
    WarningSign.NON_FADING_RASH.value: (
        "does not fade",
        "doesn't fade",
        "glass test",
        "purple spots",
    ),
    WarningSign.HOT_SWOLLEN_WITH_FEVER.value: (
        "high temperature",
        "shivering",
        "shiver",
        "chills",
    ),
    WarningSign.PAINFUL_SWELLING_OR_FEVER.value: (
        "pus",
        "fever",
        "golden crust",
        "yellow crust",
        "hot and painful",
        "infected",
        "infection",
    ),
    WarningSign.FAST_SPREADING_RASH.value: ("spreading", "spread", "all over"),
    WarningSign.CHANGED_MOLE.value: ("mole", "bleeding spot"),
    WarningSign.DEEP_PAINFUL_SPOTS.value: ("cyst", "nodule", "deep painful", "painful lump"),
    WarningSign.ACNE_NOT_BETTER.value: ("acne not better", "still have acne", "acne is not better"),
    PRODUCT_REACTION: (
        "widespread redness",
        "red all over",
        "intense itch",
        "itching badly",
        "unbearable itch",
        "severe pain",
        "very painful",
        "excruciating",
    ),
}

_WORD = re.compile(r"[a-z']+")


def keyword_signs(message: str) -> tuple[str, ...]:
    """The warning signs a message may mention, in the order of REACTION_SIGN_RULE."""
    text = " ".join(_WORD.findall(message.casefold().replace("’", "'")))
    return tuple(sign for sign, words in KEYWORDS.items() if any(word in text for word in words))


def strongest_rule(signs: list[str]) -> str:
    """The rule of the strongest sign: an emergency wins over a doctor visit."""
    rules = [REACTION_SIGN_RULE[sign] for sign in signs]
    emergency = [rule for rule in rules if RULES_BY_ID[rule].outcome.value == "EMERGENCY"]
    return (emergency or rules)[0]
