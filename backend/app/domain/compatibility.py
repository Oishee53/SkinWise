"""Products next to each other (feature 28, D-37). The compatibility agent points at two products
and one ingredient; code checks that against the real lists and writes the sentence. The agent can
add a note, never remove a rule."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import combinations

from app.domain.concern_fit import known_in
from app.domain.ingredient_lists import STRONG_ACTIVES
from app.domain.ingredient_matcher import tags_for, tags_of
from app.domain.ingredient_parser import normalise_name
from app.domain.product import Product
from app.domain.routine_composer import entry_of
from app.domain.routine_rules import raw_findings
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import IngredientTag
from app.reference.concern_knowledge import Need

REPEATS, MAY_IRRITATE = "repeats", "may_irritate"
_IRRITANTS = STRONG_ACTIVES | {IngredientTag.VITAMIN_C, IngredientTag.FRAGRANCE}
_COMMON = {Need.DRYNESS, Need.CALMING, Need.SUN_PROTECTION}  # normal in many products at once


@dataclass(frozen=True)
class Compared:
    id: str
    label: str
    names: tuple[str, ...]
    in_use: bool = False


@dataclass(frozen=True)
class RawNote:
    """As the agent answered: nothing in it is trusted."""

    id: str
    with_id: str
    kind: str
    ingredient: str


@dataclass(frozen=True)
class CompatNote:
    id: str
    text: str
    serious: bool


def _repeats(ingredient: str, item: Compared, other: Compared) -> str | None:
    for entry in known_in(ingredient):
        if set(entry.helps) <= _COMMON or entry.sunscreen_only:
            continue
        if all(any(entry in known_in(name) for name in p.names) for p in (item, other)):
            return f"It has {entry.name}, and so does {other.label}. You would use it twice."
    return None


def _irritates(ingredient: str, item: Compared, other: Compared) -> str | None:
    if normalise_name(ingredient) not in {normalise_name(name) for name in item.names}:
        return None
    if not tags_for(ingredient) & _IRRITANTS or not tags_of(other.names) & _IRRITANTS:
        return None
    known = known_in(ingredient)
    name = known[0].name if known else ingredient.strip().lower()
    return (
        f"It has {name}, and {other.label} also has an ingredient that can irritate. "
        "Together they may be too much for some skin."
    )


def checked_notes(raw: Iterable[RawNote], products: Sequence[Compared]) -> list[CompatNote]:
    """The notes that are true, one per product and kind. When some products are in use, the others
    are alternatives for each other: only one of them is chosen, so they are not compared."""
    beside_used = any(product.in_use for product in products)
    by_id = {product.id: product for product in products}
    notes: dict[tuple[str, str], CompatNote] = {}
    for note in raw:
        item, other = by_id.get(note.id), by_id.get(note.with_id)
        if item is None or other is None or item is other:
            continue
        if item.in_use:
            item, other = other, item
        if item.in_use:  # both are already used: the routine page shows those
            continue
        if beside_used and not other.in_use:
            continue
        serious = note.kind == MAY_IRRITATE
        if serious:
            text = _irritates(note.ingredient, item, other)
        else:
            text = _repeats(note.ingredient, item, other) if note.kind == REPEATS else None
        if text:
            notes.setdefault((item.id, note.kind), CompatNote(item.id, text, serious))
    return list(notes.values())


def own_notes(products: Sequence[Compared]) -> list[RawNote]:
    """What code sees itself, so it is also there when the agent is not: an ingredient that is
    enough once is in two products."""
    return [
        RawNote(one.id, two.id, REPEATS, name)
        for one, two in combinations(products, 2)
        for name in one.names
        if any(e.once and any(e in known_in(n) for n in two.names) for e in known_in(name))
    ]


def pair_problems(products: Sequence[Product]) -> list[str]:
    """For products of different kinds shown together: which two do not go together, and why."""
    problems = []
    for one, two in combinations(products, 2):
        if one.category is two.category:
            continue
        broken = sorted(
            rule_id
            for rule_id, ids in raw_findings([entry_of(one), entry_of(two)])
            if len(ids) == 2 and rule_id not in ("R-SUN-01", "R-BAL-01")
        )
        if broken:
            reason = REGISTERED[broken[0]].message
            problems.append(
                f"Do not start {one.display_name} and {two.display_name} together. {reason}"
            )
    return problems
