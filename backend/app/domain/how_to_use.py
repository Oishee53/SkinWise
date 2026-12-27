"""How to use products (feature 26, improvement step 2): fixed text from our own rules, written by
code. The AI never writes instructions, and what the rules do not say is said openly. Pure."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.current_product_warnings import ASK
from app.domain.ingredient_lists import ACIDS
from app.domain.routine_composer import time_of_day
from app.domain.routine_rules import Category, TimeOfDay
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import IngredientTag

HOW_TO_START = "This is what our rules say:"
GENERAL = (
    "Sunscreen and vitamin C: in the morning. A retinoid, an acid or benzoyl peroxide: in the "
    "evening."
)
NO_RULE = (
    "We have no rule for how often to use a product or which one goes on first: follow the label."
)
_SUN = REGISTERED["R-SUN-01"].message
_TIMES = {
    TimeOfDay.MORNING: "in the morning",
    TimeOfDay.EVENING: "in the evening",
    TimeOfDay.BOTH: "in the morning and in the evening",
}


@dataclass(frozen=True)
class InUse:
    label: str
    category: Category
    tags: frozenset[IngredientTag]
    known: bool = True  # its ingredient list could be read
    ask_doctor: bool = False  # R-CUR-01: the safety answers warn about it
    patch_testing: bool = False
    new: bool = False  # not in the routine yet


def _line(item: InUse) -> str:
    if item.ask_doctor:
        return f"{item.label}: {ASK[0].lower()}{ASK[1:]}"
    if not item.known:
        return f"{item.label}: we could not read its ingredients, so follow its label."
    when = _TIMES[time_of_day(item.category, item.tags)]
    if item.patch_testing:
        return f"{item.label}: only on the test spot until the patch test is done, then {when}."
    return f"{item.label}: {when}."


def how_to_text(items: Sequence[InUse], problems: Sequence[str]) -> str:
    """`problems` are the messages of the routine check about these products."""
    lines = [HOW_TO_START, *(map(_line, items) if items else [GENERAL]), *problems]
    told = [item for item in items if item.known and not item.ask_doctor]
    if any(item.tags & (ACIDS | {IngredientTag.RETINOID}) for item in told):
        lines.append(_SUN)
    if not items or any(item.new for item in items):
        lines += [REGISTERED["R-PATCH-01"].message, REGISTERED["R-ONE-01"].message]
    if not items or any(not item.ask_doctor for item in items):
        lines.append(NO_RULE)
    return "\n".join(dict.fromkeys(lines))
