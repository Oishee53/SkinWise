"""From-scratch routine: time of day, the routine check on a composed set, and the code-picked
cheapest compatible set (slice 5a, step 9). Pure."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations, product

from app.domain.ingredient_lists import ACIDS, DRYING
from app.domain.product import Product
from app.domain.routine_rules import Category, RoutineEntry, TimeOfDay, raw_findings
from app.domain.safety_outcome import IngredientTag

_T = IngredientTag
FALLBACK_CANDIDATES = 5


def time_of_day(category: Category, tags: frozenset[IngredientTag]) -> TimeOfDay:
    """Code sets it, not the AI: sunscreen morning; a retinoid, acid or benzoyl peroxide
    evening; vitamin C morning; the rest both (feature C README, for the reviewer)."""
    if category is Category.SUNSCREEN:
        return TimeOfDay.MORNING
    if tags & (ACIDS | {_T.RETINOID, _T.BENZOYL_PEROXIDE}):
        return TimeOfDay.EVENING
    if _T.VITAMIN_C in tags:
        return TimeOfDay.MORNING
    return TimeOfDay.BOTH


def entry_of(item: Product) -> RoutineEntry:
    tags = item.tags
    return RoutineEntry(
        id=str(item.id),
        label=item.display_name,
        category=item.category,
        time_of_day=time_of_day(item.category, tags),
        tags=tags,
        known=True,
    )


def routine_problems(picks: Sequence[Product]) -> tuple[str, ...]:
    """Rule ids the composed routine breaks (none means it passes step 9)."""
    return tuple(sorted({rule_id for rule_id, _ in raw_findings([entry_of(p) for p in picks])}))


def _penalty(picks: Sequence[Product]) -> int:
    """A cleanser without drying ingredients is preferred next to a drying targeted product."""
    targeted_drying = any(p.category is Category.TARGETED and p.tags & DRYING for p in picks)
    drying_cleanser = any(p.category is Category.CLEANSER and p.tags & DRYING for p in picks)
    return 1 if targeted_drying and drying_cleanser else 0


@dataclass(frozen=True)
class CodePick:
    picks: dict[Category, Product]
    empty: dict[Category, str]  # category left empty, with the reason


def _best_set(
    candidates: Mapping[Category, Sequence[Product]], categories: Sequence[Category]
) -> tuple[Product, ...] | None:
    pools = [list(candidates[c])[:FALLBACK_CANDIDATES] for c in categories]
    best: tuple[Product, ...] | None = None
    best_key: tuple[int, int] | None = None
    for combo in product(*pools):
        if routine_problems(combo):
            continue
        key = (_penalty(combo), sum(p.price_bdt or 0 for p in combo))
        if best_key is None or key < best_key:
            best, best_key = combo, key
    return best


def cheapest_compatible(candidates: Mapping[Category, Sequence[Product]]) -> CodePick:
    """The cheapest set with no rule break from the first 5 of each category. If none fits,
    categories are left out one at a time (the targeted product first) and the screen says why."""
    categories = [c for c, pool in candidates.items() if pool]
    empty = {
        c: "No safe product in this category within your limits."
        for c, pool in candidates.items()
        if not pool
    }
    drop_order = sorted(categories, key=lambda c: 0 if c is Category.TARGETED else 1)
    for size in range(len(categories), 0, -1):
        for dropped in combinations(drop_order, len(categories) - size):
            kept = [c for c in categories if c not in dropped]
            found = _best_set(candidates, kept)
            if found is not None:
                reason = "No product here fits safely with the rest of the routine."
                return CodePick(
                    picks=dict(zip(kept, found, strict=True)),
                    empty={**empty, **{c: reason for c in dropped}},
                )
    return CodePick({}, {**empty, **{c: "Nothing fits safely." for c in categories}})
