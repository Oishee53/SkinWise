"""From-scratch routine: time of day, the routine check on a composed set, and the code-picked
compatible set that fits best (slice 5a, step 9; feature 28). Pure."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations, product
from uuid import UUID

from app.domain.concern_fit import once_only
from app.domain.ingredient_lists import ACIDS, DRYING, STRONG_ACTIVES
from app.domain.product import Product
from app.domain.routine_rules import (
    Category,
    RoutineEntry,
    TimeOfDay,
    added_findings,
    raw_findings,
)
from app.domain.safety_outcome import IngredientTag

_T = IngredientTag
BEST_TRIED, GENTLE_TRIED = 6, 3  # at most 9 x 9 x 9 x 9 sets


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


def _plain(category: Category) -> RoutineEntry:
    times = TimeOfDay.MORNING if category is Category.SUNSCREEN else TimeOfDay.BOTH
    return RoutineEntry(category.value, "", category, times, frozenset(), True)


def fits_in_a_plan(item: Product) -> bool:
    """Whether the product can be part of a whole routine at all. A plan has a moisturiser and a
    sunscreen, so those needs are met, but products start one after another (cleanser, moisturiser,
    sunscreen, targeted): only the targeted one starts after the sunscreen."""
    around = [_plain(c) for c in (Category.MOISTURISER,) if item.category is not c]
    if item.category is Category.TARGETED:
        around.append(_plain(Category.SUNSCREEN))
    return not added_findings(around, entry_of(item))


def _penalty(picks: Sequence[RoutineEntry]) -> int:
    """A cleanser without drying ingredients is preferred next to a drying targeted product."""
    targeted_drying = any(p.category is Category.TARGETED and p.tags & DRYING for p in picks)
    drying_cleanser = any(p.category is Category.CLEANSER and p.tags & DRYING for p in picks)
    return 1 if targeted_drying and drying_cleanser else 0


@dataclass(frozen=True)
class CodePick:
    picks: dict[Category, Product]
    empty: dict[Category, str]  # category left empty, with the reason


def _to_try(pool: Sequence[Product]) -> list[Product]:
    """The best few, and the best few without a strong or drying ingredient, so that one clash
    does not empty a category."""
    gentle = [p for p in pool if not p.tags & (STRONG_ACTIVES | DRYING)]
    return list({p.id: p for p in [*pool[:BEST_TRIED], *gentle[:GENTLE_TRIED]]}.values())


def _best_set(
    pools: Mapping[Category, Sequence[Product]],
    entries: Mapping[UUID, RoutineEntry],
    scores: Mapping[UUID, int],
) -> tuple[Product, ...] | None:
    once = {p.id: once_only(p) for pool in pools.values() for p in pool}
    best: tuple[Product, ...] | None = None
    best_key: tuple[int, int, int] | None = None
    for combo in product(*pools.values()):
        key = (
            _penalty([entries[p.id] for p in combo])
            + sum(len(once[a.id] & once[b.id]) for a, b in combinations(combo, 2)),
            -sum(scores.get(p.id, 0) for p in combo),
            sum(p.price_bdt or 0 for p in combo),
        )
        if best_key is not None and key >= best_key:
            continue
        if not raw_findings([entries[p.id] for p in combo]):
            best, best_key = combo, key
    return best


def best_compatible(
    candidates: Mapping[Category, Sequence[Product]], scores: Mapping[UUID, int]
) -> CodePick:
    """The set that fits the user's needs best with no rule break; the lower total price decides
    between equal ones. If none fits, categories are left out one at a time (the targeted product
    first) and the screen says why."""
    tried = {c: _to_try(pool) for c, pool in candidates.items() if pool}
    entries = {p.id: entry_of(p) for pool in tried.values() for p in pool}
    categories = list(tried)
    empty = {
        c: "No product in this category passed your checks."
        for c, pool in candidates.items()
        if not pool
    }
    drop_order = sorted(categories, key=lambda c: 0 if c is Category.TARGETED else 1)
    for size in range(len(categories), 0, -1):
        for dropped in combinations(drop_order, len(categories) - size):
            kept = [c for c in categories if c not in dropped]
            found = _best_set({c: tried[c] for c in kept}, entries, scores)
            if found is not None:
                reason = "No product here fits with the rest of the routine."
                return CodePick(
                    picks=dict(zip(kept, found, strict=True)),
                    empty={**empty, **{c: reason for c in dropped}},
                )
    return CodePick({}, {**empty, **{c: "Nothing fits together." for c in categories}})
