"""From-scratch steps 7 to 9 (slice 5a): shortlists in parallel, compose, then the code check on
the finished routine. Compose is retried once naming the problem; then code picks (D-15)."""

from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID

from app.domain.ai_checks import RankedPick
from app.domain.product import Product
from app.domain.product_filters import apply_preferences
from app.domain.routine_composer import cheapest_compatible, routine_problems
from app.domain.routine_item_rules import PLAN_ORDER
from app.domain.routine_rules import Category
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import Exclusions
from app.services.ai_service import AiService
from app.services.shortlist_steps import AI_UNAVAILABLE, compose, shortlist_many

CODE_PICKED = "Chosen without AI: the cheapest products that fit safely together."
EMPTY = "No safe product in this category within your limits."


@dataclass(frozen=True)
class Built:
    picks: list[Product]  # in plan order: cleanser, moisturiser, sunscreen, targeted
    reasons: dict[UUID, RankedPick]
    empty: dict[str, str]
    banners: tuple[str, ...]
    ai_used: bool
    why_together: str | None


def _in_plan_order(picks: Mapping[Category, Product]) -> list[Product]:
    return [picks[c] for c in PLAN_ORDER if c in picks]


def _try_compose(
    ai: AiService, user_id: UUID, skin: dict[str, str], ordered: dict[str, list[Product]]
) -> tuple[list[Product], str | None] | None:
    problem: str | None = None
    for _ in range(2):  # the first answer and one retry
        answer = compose(ai, user_id, skin, ordered, problem)
        if answer is None:
            return None
        picks_by_id, why = answer
        by_id = {str(p.id): p for pool in ordered.values() for p in pool[:3]}
        chosen = {Category(c): by_id[item_id] for c, item_id in picks_by_id.items()}
        plan = _in_plan_order(chosen)
        broken = routine_problems(plan)
        if not broken:
            return plan, why
        problem = " ".join(REGISTERED[rule_id].message for rule_id in broken)
    return None


def build_scratch(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    pools: Mapping[str, list[Product]],
    exclusions: Exclusions,
) -> Built:
    empty = {c: EMPTY for c, pool in pools.items() if not pool}
    filled = {c: pool for c, pool in pools.items() if pool}
    if not filled:
        return Built([], {}, empty, (), False, None)
    shortlisted = shortlist_many(ai, user_id, skin, (), filled)
    ordered = {c: apply_preferences(s.ordered, exclusions) for c, s in shortlisted.items()}
    reasons = {pid: pick for s in shortlisted.values() for pid, pick in s.picks.items()}
    all_ai = all(s.ai_used for s in shortlisted.values())
    banners = [] if all_ai else [AI_UNAVAILABLE]

    composed = _try_compose(ai, user_id, skin, ordered)
    if composed is not None:
        plan, why = composed
        return Built(plan, reasons, empty, tuple(banners), True, why)

    code = cheapest_compatible({Category(c): pool for c, pool in ordered.items()})
    empty.update({c.value: reason for c, reason in code.empty.items()})
    return Built(
        _in_plan_order(code.picks),
        reasons,
        empty,
        tuple([*banners, CODE_PICKED]),
        any(s.ai_used for s in shortlisted.values()),
        None,
    )
