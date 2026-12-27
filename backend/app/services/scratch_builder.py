"""A whole routine (slice 5a, feature 28): one specialist agent for each category at the same
time, then the routine agent picks one of each, the fixed rules check the set, and the
compatibility agent looks at it. A problem goes back once; then code picks (D-15)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from app.domain.ai_checks import RankedPick
from app.domain.compatibility import CompatNote, checked_notes
from app.domain.concern_fit import Needs, fit_of, used_twice
from app.domain.product import Product
from app.domain.product_filters import apply_preferences
from app.domain.routine_composer import best_compatible, routine_problems
from app.domain.routine_item_rules import PLAN_ORDER
from app.domain.routine_rules import Category
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import Exclusions
from app.services.agent_team import (
    compare_step,
    goals_in_words,
    notes_by_product,
    notes_with_own,
)
from app.services.ai_service import COMPARE, AiService
from app.services.shortlist_steps import (
    AI_UNAVAILABLE,
    compare_call,
    compared_product,
    compose,
    shortlist_many,
)

CODE_PICKED = "Chosen without the AI: the products that fit your goals best and fit together."
EMPTY = "No product in this category passed your checks."
_AGENT = {
    Category.CLEANSER.value: "Cleanser agent",
    Category.MOISTURISER.value: "Moisturiser agent",
    Category.SUNSCREEN.value: "Sunscreen agent",
    Category.TARGETED.value: "Treatment agent",
}


@dataclass(frozen=True)
class Built:
    picks: list[Product]  # in plan order: cleanser, moisturiser, sunscreen, targeted
    reasons: dict[UUID, RankedPick]
    empty: dict[str, str]
    banners: tuple[str, ...]
    ai_used: bool
    why_together: str | None
    notes: dict[UUID, str] = field(default_factory=dict)
    steps: tuple[str, ...] = ()


def _in_plan_order(picks: Mapping[Category, Product]) -> list[Product]:
    return [picks[c] for c in PLAN_ORDER if c in picks]


@dataclass(frozen=True)
class _Request:
    ai: AiService
    user_id: UUID
    skin: dict[str, str]
    needs: Needs


def _compose_checked(
    request: _Request, ordered: dict[str, list[Product]], problem: str | None, tries: int
) -> tuple[list[Product], str | None] | None:
    """The routine agent's set once it passes the fixed rules, or None."""
    for _ in range(tries):
        answer = compose(request.ai, request.user_id, request.skin, request.needs, ordered, problem)
        if answer is None:
            return None
        picks_by_id, why = answer
        by_id = {str(p.id): p for pool in ordered.values() for p in pool[:3]}
        plan = _in_plan_order({Category(c): by_id[id_] for c, id_ in picks_by_id.items()})
        broken = [REGISTERED[rule_id].message for rule_id in routine_problems(plan)]
        broken += [f"Two products have {name}: one is enough." for name in used_twice(plan)]
        if not broken:
            return plan, why
        problem = " ".join(broken)
    return None


def _compare(request: _Request, plan: Sequence[Product]) -> list[CompatNote] | None:
    compared = [compared_product(p) for p in plan]
    call = compare_call(request.ai, request.skin, compared, frozenset())
    answer = request.ai.run_one(request.user_id, COMPARE, call)
    return None if answer is None else checked_notes(answer.notes, compared)


def _without(ordered: dict[str, list[Product]], ids: set[str]) -> dict[str, list[Product]]:
    """The lists without the products objected to, unless nothing else is left."""
    return {
        c: [p for p in pool if str(p.id) not in ids] or list(pool) for c, pool in ordered.items()
    }


def build_scratch(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    needs: Needs,
    pools: Mapping[str, list[Product]],
    exclusions: Exclusions,
) -> Built:
    """`pools` are already filtered and in the knowledge base order."""
    empty = {c: EMPTY for c, pool in pools.items() if not pool}
    filled = {c: pool for c, pool in pools.items() if pool}
    if not filled:
        return Built([], {}, empty, (), False, None)
    request = _Request(ai, user_id, skin, needs)
    total = sum(map(len, filled.values()))
    steps = [f"Knowledge base: ordered {total} products for {goals_in_words(needs)}"]
    shortlisted = shortlist_many(ai, user_id, skin, needs, filled)
    worked = [_AGENT[c] for c, s in shortlisted.items() if s.ai_used]
    missing = [_AGENT[c] for c, s in shortlisted.items() if not s.ai_used]
    if worked:
        steps.append(f"At the same time: {', '.join(worked)}")
    if missing:
        steps.append(f"Not available now: {', '.join(missing)}; the knowledge base decided")
    ordered = {c: apply_preferences(s.ordered, exclusions) for c, s in shortlisted.items()}
    reasons = {pid: pick for s in shortlisted.values() for pid, pick in s.picks.items()}
    banners = [AI_UNAVAILABLE] if not worked else []

    composed = _compose_checked(request, ordered, None, tries=2)
    if composed is None:
        steps.append("Routine agent: no usable answer, so fixed code picked the set")
        scores = {p.id: fit_of(p, needs).score for pool in ordered.values() for p in pool}
        code = best_compatible({Category(c): pool for c, pool in ordered.items()}, scores)
        empty.update({c.value: reason for c, reason in code.empty.items()})
        plan, why = _in_plan_order(code.picks), None
        if worked:
            banners.append(CODE_PICKED)
    else:
        plan, why = composed
        steps.append("Routine agent: picked one of each")
    notes = _compare(request, plan) if len(plan) > 1 and (worked or composed) else None
    steps.append(compare_step(notes, "each other"))
    serious = {note.id for note in notes or () if note.serious}
    if serious and composed is not None:
        problem = " ".join(note.text for note in notes or () if note.serious)
        again = _compose_checked(request, _without(ordered, serious), problem, tries=1)
        if again is not None:
            plan, why = again
            kept = {str(p.id) for p in plan}
            changed = not serious <= kept
            steps.append(
                "Routine agent: changed the set after that note"
                if changed
                else "Routine agent: found nothing better, so the note stays"
            )
            # A note names two products: it only stays true when nothing was replaced.
            notes = [] if changed else notes
    if plan:
        steps.append(f"Fixed rules: checked the {len(plan)} products together, no clash")
    return Built(
        plan,
        reasons,
        empty,
        tuple(banners),
        bool(worked) or composed is not None,
        why,
        notes_by_product(notes_with_own(notes, [compared_product(p) for p in plan])),
        tuple(steps),
    )
