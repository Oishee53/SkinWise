"""The products of a finished routine, checked at the shop (feature 31, slice 3).

The team has already chosen a set. A product that no longer passes leaves it, and code picks the
next one that goes with the others: asking the AI team again would take too long.
"""

from collections.abc import Callable, Mapping
from dataclasses import replace
from uuid import UUID

from app.domain.concern_fit import Needs, fit_of
from app.domain.product import Product
from app.domain.routine_composer import best_compatible, routine_problems
from app.domain.routine_rules import Category
from app.services.agent_team import notes_by_product, notes_with_own
from app.services.live_check import LiveCheck
from app.services.routine_graph import Built, in_plan_order
from app.services.shortlist_steps import compared_product

CHANGED = "Not every product passed at the shop, so code chose another set. Fixed rules: no clash"


def check_routine(
    built: Built,
    live: LiveCheck,
    load: Callable[[], Mapping[str, list[Product]]],
    needs: Needs,
) -> Built:
    """`load` reads the stored products again, through every filter, best first."""
    live.opened = 0
    names = {p.id: p.ingredients for p in built.picks}
    picks, empty = built.picks, built.empty
    looked: set[UUID] = set()
    unusable: set[UUID] = set()
    changed = False
    while new := [p for p in picks if p.id not in looked]:
        for product in new:
            looked.add(product.id)
            if live.look(product) is False:
                unusable.add(product.id)
        pools = {
            Category(c): [p for p in pool if p.id not in unusable] for c, pool in load().items()
        }
        stored = {p.id: p for pool in pools.values() for p in pool}
        kept = [stored[p.id] for p in picks if p.id in stored]
        # A new ingredient can clash with the others.
        if len(kept) == len(picks) and not routine_problems(kept):
            picks = kept
            continue
        changed = True
        scores = {p.id: fit_of(p, needs).score for pool in pools.values() for p in pool}
        code = best_compatible(pools | {p.category: [p] for p in kept}, scores)
        if any(pools[category] for category in code.empty):  # the kept ones do not allow a full set
            code = best_compatible(pools, scores)
        picks = in_plan_order(code.picks)
        empty = {c.value: reason for c, reason in code.empty.items()}
    steps = (*built.steps, *([CHANGED] if changed else []), *live.lines(picks))
    same_list = {p.id for p in picks if names.get(p.id) == p.ingredients}
    if not changed and len(same_list) == len(picks):
        return replace(built, picks=picks, steps=steps)
    # What the AI wrote was about the first set, or about an old ingredient list.
    return replace(
        built,
        picks=picks,
        empty=empty,
        reasons={id_: pick for id_, pick in built.reasons.items() if id_ in same_list},
        why_together=None,
        notes=notes_by_product(notes_with_own(None, [compared_product(p) for p in picks])),
        steps=steps,
    )
