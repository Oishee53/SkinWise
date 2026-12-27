"""One product: the concern agent and the compatibility agent work at the same time (feature 28).

Code has already filtered and ordered the products. The first agent may change the order, the
second may add checked notes; what fails is skipped.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.domain.ai_checks import RankedPick
from app.domain.compatibility import Compared, CompatNote, checked_notes, own_notes
from app.domain.concern_fit import NEED_WORDS, Needs
from app.domain.product import Product
from app.domain.records import RoutineItem
from app.domain.routine_rules import Category
from app.services.ai_service import COMPARE, SHORTLIST, AiService
from app.services.ports import CompatibilityAnswer, ShortlistAnswer
from app.services.shortlist_steps import (
    MAX_CANDIDATES,
    MAX_INGREDIENTS_SENT,
    compare_call,
    compared_items,
    compared_product,
    in_agents_order,
    pool_for_ai,
    specialist_call,
)

NOT_AVAILABLE = "not available now, so our ingredient knowledge base decided"


@dataclass(frozen=True)
class TeamAdvice:
    ordered: list[Product]
    picks: dict[UUID, RankedPick]  # the concern agent's words for its first three
    notes: dict[UUID, str]  # the compatibility agent's checked notes
    ai_used: bool
    steps: tuple[str, ...]


def goals_in_words(needs: Needs) -> str:
    words = [NEED_WORDS[wanted.need] for wanted in needs.wanted[:3]]
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def notes_by_product(notes: Sequence[CompatNote]) -> dict[UUID, str]:
    joined: dict[UUID, str] = {}
    for note in notes:
        key = UUID(note.id)
        joined[key] = f"{joined[key]} {note.text}" if key in joined else note.text
    return joined


def notes_with_own(
    notes: Sequence[CompatNote] | None, compared: Sequence[Compared]
) -> list[CompatNote]:
    """The agent's notes, and what code sees itself where the agent said nothing."""
    said = {(note.id, note.serious) for note in notes or ()}
    own = checked_notes(own_notes(compared), compared)
    return [*(notes or ()), *(note for note in own if (note.id, note.serious) not in said)]


def compare_step(notes: Sequence[CompatNote] | None, compared_with: str) -> str:
    if notes is None:
        return "Compatibility agent: not available now; the fixed clash rules still checked"
    found = f"{len(notes)} note{'s' if len(notes) != 1 else ''}" if notes else "nothing to note"
    return f"Compatibility agent: compared them with {compared_with}, {found}"


def advise(
    ai: AiService,
    user_id: UUID,
    category: Category,
    skin: dict[str, str],
    needs: Needs,
    pool: Sequence[Product],
    kept: Sequence[RoutineItem],
    products: dict[UUID, Product],
) -> TeamAdvice:
    """`pool` is already filtered and in the knowledge base order."""
    if not pool:
        return TeamAdvice([], {}, {}, False, ())
    shown = pool_for_ai(pool, MAX_CANDIDATES)
    in_use = compared_items(kept, products)
    compared = [*in_use, *map(compared_product, shown)]
    calls: list[tuple[str, Callable[[], ShortlistAnswer | CompatibilityAnswer]]] = [
        (SHORTLIST, specialist_call(ai, category.value, skin, needs, shown, MAX_INGREDIENTS_SENT))
    ]
    if in_use:
        typed = frozenset(str(item.id) for item in kept if item.product_id is None)
        calls.append((COMPARE, compare_call(ai, skin, compared, typed)))
    answers = ai.run_many(user_id, calls)

    ranked = in_agents_order(answers[0], shown, pool, needs)
    looked = f"compared the best {len(shown)}" if ranked.ai_used else NOT_AVAILABLE
    steps = [
        f"Knowledge base: ordered {len(pool)} products for {goals_in_words(needs)}",
        f"Concern agent: {looked}",
    ]
    notes: list[CompatNote] | None = []
    if in_use:
        answer = answers[1]
        notes = (
            checked_notes(answer.notes, compared)
            if isinstance(answer, CompatibilityAnswer)
            else None
        )
        steps.append(compare_step(notes, f"your {len(in_use)} in use"))
        notes = notes_with_own(notes, compared)
    serious = {note.id for note in notes or () if note.serious}
    ordered = sorted(ranked.ordered, key=lambda p: str(p.id) in serious)
    return TeamAdvice(
        ordered, ranked.picks, notes_by_product(notes or ()), ranked.ai_used, tuple(steps)
    )
