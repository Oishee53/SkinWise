"""R-CUR-01 (D-24): "ask your doctor or pharmacist" warnings about products already in use.

The text never tells the user to stop and never names a diagnosis. Only ingredient tags
trigger a warning, never a product's category. Unknown products are not warned about.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.ingredient_lists import TARGETED_ACTIVES
from app.domain.ingredient_matcher import avoid_hits, tags_of
from app.domain.safety_outcome import IngredientTag
from app.domain.safety_rules import (
    RULES_BY_ID,
    HealthAnswers,
    caution_exclusions,
    caution_skipped,
)

ASK = "Ask your doctor or pharmacist whether this suits you."
SKIPPED = "You did not answer, so we assume yes."

_REASON = {
    "R-PREG-01": "You said you may be pregnant, breastfeeding or trying",
    "R-PREG-02": "You said you may be pregnant, breastfeeding or trying",
    "R-PREG-03": "You said you may be pregnant, breastfeeding or trying",
    "R-ISO-01": "You said you finished isotretinoin in the last 12 months",
    "R-ISO-02": "You said you are taking isotretinoin",
    "R-RX-01": "You said you use a prescribed skin product",
    "R-PROC-01": "You said you had a skin procedure in the last 4 weeks",
    "R-COND-01": "You said you have eczema or rosacea",
    "R-COND-02": "You said you have a known skin condition",
}


@dataclass(frozen=True)
class CurrentItem:
    id: str
    label: str
    names: tuple[str, ...]  # recognised names, even from a partial list
    known: bool


@dataclass(frozen=True)
class CurrentWarning:
    item_id: str
    label: str
    rule_ids: tuple[str, ...]
    reasons: tuple[str, ...]


def _fired(health: HealthAnswers, tags: frozenset[IngredientTag]) -> list[tuple[str, bool]]:
    """The rules that rule out one of these tags, and whether the question was skipped."""
    rule_ids, _ = caution_exclusions(health)
    skipped = caution_skipped(health)
    fired: list[tuple[str, bool]] = []
    for rule_id in rule_ids:
        effect = RULES_BY_ID[rule_id].effect
        excluded = effect.excluded_tags | (
            TARGETED_ACTIVES if effect.no_targeted_actives else set()
        )
        if rule_id in _REASON and tags & excluded:
            fired.append((rule_id, rule_id in skipped))
    return fired


def why_avoided(health: HealthAnswers, tags: frozenset[IngredientTag]) -> tuple[str, ...]:
    """The answers that speak against these tags, each as a sentence."""
    said = (SKIPPED if skip else f"{_REASON[rule_id]}." for rule_id, skip in _fired(health, tags))
    return tuple(dict.fromkeys(said))


def _rule_hits(health: HealthAnswers, tags: frozenset[IngredientTag]) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    for rule_id, skip in _fired(health, tags):
        reason = f"{_REASON[rule_id]}, and it contains an ingredient that is usually avoided then."
        if skip:
            reason = f"{SKIPPED} It contains an ingredient that is usually avoided then."
        hits.append((rule_id, reason))
    return hits


def current_warnings(
    items: Sequence[CurrentItem], health: HealthAnswers | None, avoid_texts: Sequence[str]
) -> tuple[CurrentWarning, ...]:
    """`health` is None when there is no usable assessment: then only hydroquinone (R-HQ-01,
    every user) and the avoid list are checked."""
    warnings: list[CurrentWarning] = []
    for item in items:
        if not item.known:
            continue
        tags = tags_of(item.names)
        hits: list[tuple[str, str]] = []
        if IngredientTag.HYDROQUINONE in tags:
            hits.append(("R-HQ-01", "It contains hydroquinone."))
        if health is not None:
            hits.extend(_rule_hits(health, tags))
        if avoid_hits(avoid_texts, item.names):
            hits.append(("R-ALG-01", "It contains an ingredient on your avoid list."))
        if not hits:
            continue
        rule_ids = tuple(dict.fromkeys(rule_id for rule_id, _ in hits))
        reasons = tuple(dict.fromkeys(reason for _, reason in hits))
        warnings.append(CurrentWarning(item.id, item.label, rule_ids, (*reasons, ASK)))
    return tuple(warnings)
