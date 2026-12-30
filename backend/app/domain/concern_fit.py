"""How well a product fits the user's concerns, from its ingredient list and the knowledge base
(feature 28, D-35). No AI. It only orders products: it never brings back an excluded one.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from app.domain.ingredient_lists import STRONG_ACTIVES
from app.domain.ingredient_matcher import tags_for
from app.domain.ingredient_parser import name_variants, normalise_name
from app.domain.product import Product
from app.domain.routine_rules import Category
from app.domain.skin_profile import Concern, Profile, SkinType, Tri
from app.reference.concern_knowledge import (
    KNOWLEDGE,
    LESS_SUITED,
    ONE_PERCENT,
    Evidence,
    Known,
    LessSuited,
    Need,
    Skin,
)

TOP_GOAL, OTHER_CONCERN, SKIN_NEED = 10, 2, 1  # the top goal outweighs all the others together
NAMED, FULL, LOW = 3, 2, 1  # amount: named after it, or guessed from the place in the list
WASHED_OFF = 1
LESS_SUITED_COST = 10
LATE_PLACE = 15
SHOWN_PER_NEED = 2
SHOWN_NEEDS = 3
EVIDENCE_WORD = {Evidence.GOOD: "good", Evidence.SOME: "some", Evidence.EARLY: "early"}

NEED_WORDS: dict[str, str] = {
    Need.BREAKOUTS: "breakouts",
    Need.DARK_MARKS: "dark marks",
    Need.DRYNESS: "dryness",
    Need.OILINESS: "oiliness",
    Need.UNEVEN_DULL: "uneven or dull skin",
    Need.FINE_LINES: "fine lines",
    Need.SUN_PROTECTION: "sun protection",
    Need.CALMING: "calming sensitive skin",
}


@dataclass(frozen=True)
class Wanted:
    need: Need
    weight: int


@dataclass(frozen=True)
class Needs:
    """What the user wants help with, most important first, and how the skin is."""

    wanted: tuple[Wanted, ...]
    skin: frozenset[Skin]

    @property
    def top(self) -> tuple[Need, ...]:
        """What counts most: the concerns named in the chat, or else the goal of the profile."""
        return tuple(w.need for w in self.wanted if w.weight == TOP_GOAL)


@dataclass(frozen=True)
class Match:
    need: str
    ingredient: str
    evidence: str  # good, some or early
    low_amount: bool
    source: str


@dataclass(frozen=True)
class Fit:
    score: int
    matches: tuple[Match, ...]
    less_suited: tuple[str, ...]


def needs_of(profile: Profile, asked: Sequence[Concern] = ()) -> Needs:
    """The needs in order. The concerns named in the chat count the same, and go before the
    profile's own goals."""
    top = tuple(asked) or (profile.top_goal,)
    goals = [*top, profile.top_goal, *profile.other_concerns]
    weights: dict[Need, int] = {}
    for concern in goals:
        weights.setdefault(Need(concern.value), TOP_GOAL if concern in top else OTHER_CONCERN)
    dry = profile.skin_type is SkinType.DRY or profile.dehydrated is Tri.YES
    from_skin = (
        (profile.sensitive is Tri.YES, Need.CALMING, OTHER_CONCERN),
        (dry, Need.DRYNESS, SKIN_NEED),
        (profile.skin_type is SkinType.OILY, Need.OILINESS, SKIN_NEED),
        (profile.acne_prone is Tri.YES, Need.BREAKOUTS, SKIN_NEED),
    )
    for applies, need, weight in from_skin:
        if applies:
            weights.setdefault(need, weight)
    breaks_out = profile.acne_prone is Tri.YES or Need.BREAKOUTS.value in {c.value for c in goals}
    skin = {
        Skin.SENSITIVE: profile.sensitive is Tri.YES,
        Skin.DRY: dry,
        Skin.BREAKS_OUT: breaks_out,
    }
    return Needs(
        tuple(Wanted(need, weight) for need, weight in weights.items()),
        frozenset(kind for kind, applies in skin.items() if applies),
    )


@lru_cache(maxsize=8192)
def known_in(label_name: str) -> tuple[Known, ...]:
    """The knowledge entries a label name stands for."""
    variants = name_variants(label_name)
    return tuple(entry for entry in KNOWLEDGE if any(map(entry.label.search, variants)))


def _amounts(product: Product) -> dict[str, tuple[Known, int]]:
    """Every known ingredient of the product with a guess of its amount."""
    title = normalise_name(product.name)
    found: dict[str, tuple[Known, int]] = {}
    late = False
    for place, name in enumerate(product.ingredients or ()):
        late = late or place >= LATE_PLACE
        for entry in known_in(name):
            if entry.sunscreen_only and product.category is not Category.SUNSCREEN:
                continue
            if entry.label.search(title) or (entry.title and entry.title.search(title)):
                amount = NAMED
            else:
                amount = LOW if late and not entry.tiny else FULL
            if entry.name not in found or found[entry.name][1] < amount:
                found[entry.name] = (entry, amount)
        late = late or bool(ONE_PERCENT.search(normalise_name(name)))
    return found


def _points(entry: Known, amount: int, need: Need, category: Category) -> int:
    if category is Category.CLEANSER and not entry.in_wash:
        return WASHED_OFF
    return entry.helps[need] * amount


def _suits_less(product: Product, rule: LessSuited) -> bool:
    for name in product.ingredients or ():
        if tags_for(name) & rule.tags:
            return True
        if rule.label and any(map(rule.label.search, name_variants(name))):
            return True
    return False


def fit_of(product: Product, needs: Needs) -> Fit:
    """The score, what helps with which need, and what suits this skin less."""
    amounts = _amounts(product)
    score = 0
    matches: list[Match] = []
    for wanted in needs.wanted:
        helpers = sorted(
            (
                (_points(entry, amount, wanted.need, product.category), entry, amount)
                for entry, amount in amounts.values()
                if wanted.need in entry.helps
            ),
            key=lambda item: (-item[0], -item[1].helps[wanted.need], item[1].name),
        )
        if not helpers:
            continue
        score += wanted.weight * (helpers[0][0] + (1 if len(helpers) > 1 else 0))
        if len({match.need for match in matches}) < SHOWN_NEEDS:
            matches += [
                Match(
                    wanted.need.value,
                    entry.name,
                    EVIDENCE_WORD[entry.helps[wanted.need]],
                    amount == LOW,
                    entry.other_sources.get(wanted.need, entry.source),
                )
                for _, entry, amount in helpers[:SHOWN_PER_NEED]
            ]
    notes = tuple(
        rule.note for rule in LESS_SUITED if rule.skin in needs.skin and _suits_less(product, rule)
    )
    needless = any(
        tags_for(name) & STRONG_ACTIVES
        and not any(need in entry.helps for entry in known_in(name) for need in needs.top)
        for name in product.ingredients or ()
    )
    # Between equals, the one without a strong active that no top goal needs.
    score -= LESS_SUITED_COST * len(notes) + needless
    return Fit(score, tuple(matches), notes)


def amount_of(product: Product, entry: Known) -> int:
    """0: the product does not have it."""
    found = _amounts(product).get(entry.name)
    return found[1] if found else 0


def once_only(product: Product) -> frozenset[str]:
    """What one product of a routine is enough for, when there is more than a trace of it and it
    stays on the skin."""
    if product.category is Category.CLEANSER:
        return frozenset()
    return frozenset(
        name for name, (entry, amount) in _amounts(product).items() if entry.once and amount > LOW
    )


def used_twice(products: Sequence[Product]) -> tuple[str, ...]:
    seen: set[str] = set()
    twice: set[str] = set()
    for product in products:
        names = once_only(product)
        twice |= seen & names
        seen |= names
    return tuple(sorted(twice))


def by_fit(products: Sequence[Product], needs: Needs) -> list[Product]:
    """Best fit first; the lower price, then the name, decides between equal ones."""
    return sorted(
        products,
        key=lambda p: (-fit_of(p, needs).score, p.price_bdt or 10**9, p.display_name.lower()),
    )
