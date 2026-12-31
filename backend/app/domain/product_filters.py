"""Hard filters, the ingredient check, history and ordering (search steps 3 to 5, doc 02).

The search, the choose re-check and the start-using re-check all use `rejection`, so the rules
exist once.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from app.domain.concern_fit import NEED_WORDS, Fit
from app.domain.ingredient_lists import TARGETED_ACTIVES
from app.domain.ingredient_matcher import avoid_hits
from app.domain.korean_brands import is_korean_brand
from app.domain.product import Product, ingredients_are_current, price_is_current, product_keys
from app.domain.routine_rules import Category
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import Exclusions, IngredientTag

_T = IngredientTag


@dataclass(frozen=True)
class Constraints:
    exclusions: Exclusions
    avoid_texts: tuple[str, ...]
    budget_bdt: int
    excluded_product_ids: frozenset[UUID]
    reported_product_ids: frozenset[UUID]
    blocked_names: frozenset[str]  # normalised names of excluded or reported typed products
    now: datetime


class Rejection(StrEnum):
    NOT_KOREAN = "not_korean"
    NO_INGREDIENTS = "R-ING-01"
    HYDROQUINONE = "R-HQ-01"
    SAFETY = "safety_answers"
    AVOID_LIST = "R-ALG-01"
    EXCLUDED = "excluded"
    REPORTED = "R-HIST-01"
    OUT_OF_STOCK = "out_of_stock"
    NO_PRICE = "no_price"
    OVER_BUDGET = "over_budget"


REJECTION_TEXT: dict[Rejection, str] = {
    Rejection.NOT_KOREAN: "It is not from a Korean brand on our reviewed list.",
    Rejection.NO_INGREDIENTS: REGISTERED["R-ING-01"].message,
    Rejection.HYDROQUINONE: REGISTERED["R-HQ-01"].message,
    Rejection.SAFETY: "Your newest safety answers rule it out.",
    Rejection.AVOID_LIST: REGISTERED["R-ALG-01"].message,
    Rejection.EXCLUDED: "You asked us not to show this product again.",
    Rejection.REPORTED: REGISTERED["R-HIST-01"].message,
    Rejection.OUT_OF_STOCK: "It is out of stock.",
    Rejection.NO_PRICE: "Its price is not known or is out of date.",
    Rejection.OVER_BUDGET: "It costs more than your budget.",
}


# Words in a product name that mean a treatment, though the shop files it as a basic. Azelaic
# acid, for example, is an acne treatment that no safety list holds.
_TREATMENT = re.compile(
    r"exfoliat|\bpeel|\bscrub|\b(aha|bha|pha)\b|\bacne\b|blemish|blackhead|azelaic|kojic"
    r"|\bretin|bakuchiol|\bvita(min)? c\b|dark spot|melasma|\bdrying\b|sebum|oil control",
    re.IGNORECASE,
)
_SPF = re.compile(r"\bspf\s*(\d+)", re.IGNORECASE)


def _is_gentle(product: Product) -> bool:
    """By the name only. A sunscreen that does not state its SPF is not offered."""
    if _TREATMENT.search(product.name):
        return False
    spf = _SPF.search(product.name)
    return product.category is not Category.SUNSCREEN or (spf is not None and int(spf[1]) >= 30)


def excluded_by_safety(product: Product, exclusions: Exclusions) -> bool:
    tags = product.tags
    if exclusions.gentle_only and not _is_gentle(product):
        return True
    if tags & exclusions.excluded_tags:
        return True
    if exclusions.no_targeted_actives:
        return product.category is Category.TARGETED or bool(tags & TARGETED_ACTIVES)
    return False


def rejection(
    product: Product, constraints: Constraints, *, check_stock_and_budget: bool = True
) -> Rejection | None:
    """The first reason the product may not be offered, or None. Stock and budget are not
    re-checked at "start using" (slice 6a)."""
    if not is_korean_brand(product.brand):
        return Rejection.NOT_KOREAN
    if not ingredients_are_current(product, constraints.now):
        return Rejection.NO_INGREDIENTS
    if _T.HYDROQUINONE in product.tags:
        return Rejection.HYDROQUINONE
    if excluded_by_safety(product, constraints.exclusions):
        return Rejection.SAFETY
    if avoid_hits(constraints.avoid_texts, product.ingredients or ()):
        return Rejection.AVOID_LIST
    if product.id in constraints.excluded_product_ids:
        return Rejection.EXCLUDED
    if product.id in constraints.reported_product_ids or (
        product_keys(product) & constraints.blocked_names
    ):
        return Rejection.REPORTED
    if not check_stock_and_budget:
        return None
    if product.in_stock is not True:
        return Rejection.OUT_OF_STOCK
    if product.price_bdt is None or not price_is_current(product, constraints.now):
        return Rejection.NO_PRICE
    if product.price_bdt > constraints.budget_bdt:
        return Rejection.OVER_BUDGET
    return None


def has_current_data(product: Product, now: datetime) -> bool:
    """A product the search could use at all: a current price and a current readable list."""
    return price_is_current(product, now) and ingredients_are_current(product, now)


def price_order(products: Sequence[Product]) -> list[Product]:
    """Lowest price first, ties by name."""
    return sorted(products, key=lambda p: (p.price_bdt or 10**9, p.display_name.lower()))


def apply_preferences(ordered: Sequence[Product], exclusions: Exclusions) -> list[Product]:
    """R-PREG-01 and R-PREG-04, applied by code after any other order: mineral sunscreens first,
    then products with a preferred ingredient, then the rest. Nothing excluded comes back."""

    def key(product: Product) -> tuple[int, int]:
        mineral = (
            exclusions.prefer_mineral_sunscreen
            and product.category is Category.SUNSCREEN
            and _T.MINERAL_UV_FILTER in product.tags
        )
        preferred = exclusions.prefer_pregnancy_preferred and _T.PREGNANCY_PREFERRED in product.tags
        return (0 if mineral else 1, 0 if preferred else 1)

    return sorted(ordered, key=key)  # sorted() is stable, so the earlier order stays inside


PATCH_CAUTION = (
    "Patch test first: twice a day for 7 to 10 days on a coin-sized spot on the inner arm or "
    "elbow (R-PATCH-01)."
)


def fixed_cautions(
    product: Product, exclusions: Exclusions, less_suited: Sequence[str] = ()
) -> tuple[str, ...]:
    cautions = [*less_suited, PATCH_CAUTION, *exclusions.notes]
    tags = product.tags
    if tags & {_T.RETINOID, _T.EXFOLIATING_ACID, _T.SALICYLIC_ACID}:
        cautions.append("Use a sunscreen every morning with this product (R-SUN-01).")
    return tuple(dict.fromkeys(cautions))


def code_reason(fit: Fit, has_avoid_list: bool) -> str:
    """Why the product is shown: what helps with what, then the checks it passed."""
    checks = "your safety answers, your avoid list" if has_avoid_list else "your safety answers"
    passed = f"It passes {checks} and your budget."
    if not fit.matches:
        return f"We found nothing in it that targets your concerns. {passed}"
    first = fit.matches[0].need
    names = " and ".join(match.ingredient for match in fit.matches if match.need == first)
    return f"Chosen for {NEED_WORDS[first]}: it has {names}. {passed}"
