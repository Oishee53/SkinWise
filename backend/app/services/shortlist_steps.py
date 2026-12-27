"""The specialist agents of a search (doc 02, feature 28): what each is sent and how its answer
is used. The knowledge base order is the start; an agent that fails changes nothing.

Payloads carry no safety answers, no email and no free text (D-05). Shop text travels only as
data in its own field. Every answer is checked against its input before use.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from uuid import UUID

from app.domain.ai_checks import (
    InvalidAiAnswer,
    RankedPick,
    check_compose,
    check_shortlist,
    clean_ai_text,
)
from app.domain.compatibility import Compared
from app.domain.concern_fit import NEED_WORDS, Fit, Needs, fit_of, known_in
from app.domain.ingredient_matcher import is_listed
from app.domain.product import Product, clean_text
from app.domain.records import RoutineItem
from app.domain.skin_profile import Concern, Profile
from app.services.ai_service import SHORTLIST, AiService
from app.services.ports import (
    CompatibilityAnswer,
    CompatibilityRequest,
    ComposeAnswer,
    ComposeRequest,
    ShortlistAnswer,
    ShortlistCandidate,
    ShortlistRequest,
)
from app.services.routine_context import item_label, item_names

# Small on purpose: the free AI plan allows about 8,000 tokens a minute. Every safety filter has
# already read the full list, so a shorter one here hides nothing.
MAX_CANDIDATES = 8
MAX_INGREDIENTS_SENT = 20
# A whole routine asks four specialists in one minute.
ROUTINE_CANDIDATES = 4
ROUTINE_INGREDIENTS_SENT = 10
MAX_COMPARED_NAMES = 12
AI_UNAVAILABLE = (
    "The AI helpers are not available now. Products are ordered by our ingredient knowledge base."
)


def skin_payload(profile: Profile, asked: Concern | None = None) -> dict[str, str]:
    """Skin details, goals and climate only. A concern asked for in the chat is the top goal."""
    goal = asked or profile.top_goal
    others = [c for c in (profile.top_goal, *profile.other_concerns) if c is not goal]
    return {
        "skin_type": profile.skin_type.value,
        "acne_prone": profile.acne_prone.value,
        "dehydrated": profile.dehydrated.value,
        "sensitive": profile.sensitive.value,
        "top_goal": goal.value,
        "other_concerns": ", ".join(c.value for c in others),
        "weather": profile.weather.value,
        "air_conditioning": {True: "yes", False: "no", None: "not_sure"}[profile.air_conditioning],
    }


def compared_items(
    items: Sequence[RoutineItem], products: Mapping[UUID, Product]
) -> list[Compared]:
    """The products in use, for the compatibility agent. A product the user typed in goes without
    its name, and only with ingredients we know: on a safety list or in the knowledge base."""
    compared = []
    for item in items:
        names = item_names(item, dict(products))
        label = clean_text(item_label(item, dict(products)))
        if item.product_id is None:
            names = tuple(name for name in names if is_listed(name) or known_in(name))
        if names:
            shown = tuple(clean_text(name, 80) for name in names)
            compared.append(Compared(str(item.id), label, shown, in_use=True))
    return compared


def compared_product(product: Product) -> Compared:
    names = tuple(clean_text(name, 80) for name in product.ingredients or ())
    return Compared(str(product.id), clean_text(product.display_name), names)


def _worth_sending(names: Sequence[str]) -> tuple[str, ...]:
    """Only what can matter next to another product: known helpers and names on a safety list.
    Everything else (water, thickeners) costs tokens and cannot become a note."""
    return tuple(name for name in names if is_listed(name) or known_in(name))[:MAX_COMPARED_NAMES]


def compare_call(
    ai: AiService, skin: dict[str, str], products: Sequence[Compared], typed: frozenset[str]
) -> Callable[[], CompatibilityAnswer]:
    request = CompatibilityRequest(
        skin,
        tuple(
            replace(
                p,
                label="a product the user added" if p.id in typed else p.label,
                names=_worth_sending(p.names),
            )
            for p in products
        ),
    )
    return lambda: ai.llm.compare(request)


def _helps(fit: Fit) -> tuple[str, ...]:
    return tuple(
        f"{NEED_WORDS[m.need]}: {m.ingredient} ({m.evidence} evidence"
        f"{', low in the list' if m.low_amount else ''})"
        for m in fit.matches
    )


def candidate_of(product: Product, needs: Needs, ingredients: int) -> ShortlistCandidate:
    return ShortlistCandidate(
        id=str(product.id),
        name=clean_text(product.display_name),
        price_bdt=product.price_bdt or 0,
        ingredients=tuple(
            clean_text(name, 80) for name in (product.ingredients or ())[:ingredients]
        ),
        helps=_helps(fit_of(product, needs)),
    )


@dataclass(frozen=True)
class Shortlisted:
    ordered: list[Product]
    picks: dict[UUID, RankedPick]  # AI reason and caution of the top 3
    ai_used: bool


def _apply(answer: object, pool: list[Product], needs: Needs) -> Shortlisted | None:
    if not isinstance(answer, ShortlistAnswer):
        return None
    try:
        picks = check_shortlist(answer.ranked_ids, answer.explanations, [str(p.id) for p in pool])
    except InvalidAiAnswer:
        return None
    by_id = {str(p.id): p for p in pool}
    top = needs.wanted[0].need

    def place(product: Product) -> tuple[bool, int]:
        """The agent orders; it cannot put a product with nothing for the top goal, or one that
        suits this skin less, before one without that problem."""
        fit = fit_of(product, needs)
        return top not in {match.need for match in fit.matches}, len(fit.less_suited)

    ordered = sorted((by_id[pick.id] for pick in picks), key=place)
    return Shortlisted(ordered, {by_id[p.id].id: p for p in picks}, True)


def pool_for_ai(ordered: Sequence[Product], size: int = MAX_CANDIDATES) -> list[Product]:
    """The products the AI may rank: the first of every brand, then the others, keeping the order.
    Without this a large catalogue shows it eight cheap products of one brand."""
    first = {p.brand: p.id for p in reversed(ordered)}
    others = [p for p in ordered if first[p.brand] != p.id]
    return [*(p for p in ordered if first[p.brand] == p.id), *others][:size]


def specialist_call(
    ai: AiService,
    category: str,
    skin: dict[str, str],
    needs: Needs,
    shown: Sequence[Product],
    ingredients: int,
) -> Callable[[], ShortlistAnswer]:
    candidates = tuple(candidate_of(p, needs, ingredients) for p in shown)
    request = ShortlistRequest(category, skin, candidates)
    return lambda: ai.llm.shortlist(request)


def in_agents_order(
    answer: object, shown: list[Product], pool: Sequence[Product], needs: Needs
) -> Shortlisted:
    """The specialist's order, then the products it did not see. Without a usable answer the
    knowledge base order stays."""
    applied = _apply(answer, shown, needs)
    if applied is None:
        return Shortlisted(list(pool), {}, False)
    seen = {p.id for p in shown}
    return replace(applied, ordered=applied.ordered + [p for p in pool if p.id not in seen])


def shortlist_many(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    needs: Needs,
    pools: Mapping[str, list[Product]],
) -> dict[str, Shortlisted]:
    """One specialist agent for each category, all at the same time."""
    shown = {c: pool_for_ai(pool, ROUTINE_CANDIDATES) for c, pool in pools.items() if pool}
    calls = [
        (SHORTLIST, specialist_call(ai, c, skin, needs, few, ROUTINE_INGREDIENTS_SENT))
        for c, few in shown.items()
    ]
    answers = ai.run_many(user_id, calls)
    return {
        c: in_agents_order(answer, shown[c], pools[c], needs)
        for c, answer in zip(shown, answers, strict=True)
    }


def compose(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    needs: Needs,
    top: Mapping[str, list[Product]],
    problem: str | None,
) -> tuple[dict[str, str], str | None] | None:
    """One compose call: one id per category from its top 3. None means fall back to code."""
    request = ComposeRequest(
        skin=skin,
        top_by_category={
            c: tuple(candidate_of(p, needs, ROUTINE_INGREDIENTS_SENT) for p in pool[:3])
            for c, pool in top.items()
        },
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
