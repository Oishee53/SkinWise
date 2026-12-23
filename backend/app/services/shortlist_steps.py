"""Search steps 7 and 8 (doc 02): the AI shortlist and compose jobs, with their payloads.

Payloads carry no safety answers, no email and no free text (D-05). Shop text travels only as
data in its own field. Every answer is checked against its input before use.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.domain.ai_checks import (
    InvalidAiAnswer,
    RankedPick,
    check_compose,
    check_shortlist,
    clean_ai_text,
)
from app.domain.ingredient_matcher import is_listed
from app.domain.product import Product, clean_text
from app.domain.records import RoutineItem
from app.domain.skin_profile import Profile
from app.services.ai_service import AiService
from app.services.ports import (
    ComposeAnswer,
    ComposeRequest,
    ShortlistAnswer,
    ShortlistCandidate,
    ShortlistRequest,
)
from app.services.routine_context import item_names

MAX_CANDIDATES = 15
MAX_INGREDIENTS_SENT = 60
AI_UNAVAILABLE = "AI explanation is unavailable. Products are ordered by price."


def skin_payload(profile: Profile) -> dict[str, str]:
    """Skin details, goals and climate only."""
    return {
        "skin_type": profile.skin_type.value,
        "acne_prone": profile.acne_prone.value,
        "dehydrated": profile.dehydrated.value,
        "sensitive": profile.sensitive.value,
        "top_goal": profile.top_goal.value,
        "other_concerns": ", ".join(c.value for c in profile.other_concerns),
        "weather": profile.weather.value,
        "air_conditioning": {True: "yes", False: "no", None: "not_sure"}[profile.air_conditioning],
    }


def kept_payload(items: Sequence[RoutineItem], products: Mapping[UUID, Product]) -> tuple[str, ...]:
    """Ingredient names of kept products. For the user's own typed lists, only names that are on
    the safety lists (doc 05)."""
    names: list[str] = []
    for item in items:
        listed = item_names(item, dict(products))
        if item.product_id is None:
            listed = tuple(name for name in listed if is_listed(name))
        names.extend(clean_text(name, 80) for name in listed)
    return tuple(dict.fromkeys(names))[: MAX_INGREDIENTS_SENT * 3]


def candidate_of(product: Product) -> ShortlistCandidate:
    return ShortlistCandidate(
        id=str(product.id),
        name=clean_text(product.display_name),
        price_bdt=product.price_bdt or 0,
        ingredients=tuple(
            clean_text(name, 80) for name in (product.ingredients or ())[:MAX_INGREDIENTS_SENT]
        ),
    )


@dataclass(frozen=True)
class Shortlisted:
    ordered: list[Product]
    picks: dict[UUID, RankedPick]  # AI reason and caution of the top 3
    ai_used: bool


def _apply(answer: ShortlistAnswer | None, pool: list[Product]) -> Shortlisted | None:
    if answer is None:
        return None
    try:
        picks = check_shortlist(answer.ranked_ids, answer.explanations, [str(p.id) for p in pool])
    except InvalidAiAnswer:
        return None
    by_id = {str(p.id): p for p in pool}
    ordered = [by_id[pick.id] for pick in picks]
    return Shortlisted(ordered, {by_id[p.id].id: p for p in picks}, True)


def shortlist_many(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    kept: tuple[str, ...],
    pools: Mapping[str, list[Product]],
) -> dict[str, Shortlisted]:
    """One shortlist call per category, in parallel. A failed category keeps price order."""
    categories = [c for c, pool in pools.items() if pool]

    def call_for(category: str) -> Callable[[], ShortlistAnswer]:
        pool = pools[category][:MAX_CANDIDATES]
        request = ShortlistRequest(category, skin, kept, tuple(candidate_of(p) for p in pool))
        return lambda: ai.llm.shortlist(request)

    answers = ai.run_many(user_id, "shortlist", [call_for(c) for c in categories])
    results: dict[str, Shortlisted] = {}
    for category, answer in zip(categories, answers, strict=True):
        pool = pools[category][:MAX_CANDIDATES]
        applied = _apply(answer, pool)
        rest = pools[category][MAX_CANDIDATES:]
        if applied is None:
            results[category] = Shortlisted(list(pools[category]), {}, False)
        else:
            results[category] = Shortlisted(applied.ordered + rest, applied.picks, True)
    return results


def compose(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    top: Mapping[str, list[Product]],
    problem: str | None,
) -> tuple[dict[str, str], str | None] | None:
    """One compose call: one id per category from its top 3. None means fall back to code."""
    request = ComposeRequest(
        skin=skin,
        top_by_category={c: tuple(candidate_of(p) for p in pool[:3]) for c, pool in top.items()},
        problem=problem,
    )

    def call() -> ComposeAnswer:
        return ai.llm.compose(request)

    answer = ai.run_one(user_id, "compose_routine", call)
    if answer is None:
        return None
    try:
        picks = check_compose(
            answer.picks, {c: [str(p.id) for p in pool[:3]] for c, pool in top.items()}
        )
    except InvalidAiAnswer:
        return None
    return picks, clean_ai_text(answer.why_together)
