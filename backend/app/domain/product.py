"""A catalogue product, its age limits (D-28) and the normalised name used for matching."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.domain.ingredient_matcher import tags_of
from app.domain.korean_brands import brand_in_name
from app.domain.routine_rules import Category
from app.domain.safety_outcome import IngredientTag

PRICE_MAX_AGE = timedelta(days=7)
INGREDIENTS_MAX_AGE = timedelta(days=30)
MAX_NAME_LENGTH = 150

_NOT_WORD = re.compile(r"[^\w]+")


@dataclass(frozen=True)
class Product:
    id: UUID
    source_url: str
    name: str
    brand: str
    category: Category
    price_bdt: int | None  # None: unknown, never zero
    in_stock: bool | None
    ingredients: tuple[str, ...] | None  # only a readable list; otherwise None
    price_fetched_at: datetime | None
    ingredients_fetched_at: datetime | None

    @property
    def tags(self) -> frozenset[IngredientTag]:
        return tags_of(self.ingredients or ())

    @property
    def display_name(self) -> str:
        return (
            self.name
            if self.name.replace("\u2019", "'").lower().startswith(self.brand.lower())
            or brand_in_name(self.name) == self.brand
            else (f"{self.brand} {self.name}")
        )


def normalise_product_name(name: str) -> str:
    """Case, spacing and punctuation ignored (R-HIST-01 for typed products)."""
    text = unicodedata.normalize("NFKC", name).casefold()
    return " ".join(_NOT_WORD.sub(" ", text).split())


def product_keys(product: Product) -> frozenset[str]:
    return frozenset(
        {normalise_product_name(product.name), normalise_product_name(product.display_name)}
    )


def price_is_current(product: Product, now: datetime) -> bool:
    fetched = product.price_fetched_at
    return fetched is not None and now - fetched < PRICE_MAX_AGE


def ingredients_are_current(product: Product, now: datetime) -> bool:
    fetched = product.ingredients_fetched_at
    return (
        product.ingredients is not None
        and fetched is not None
        and now - fetched < INGREDIENTS_MAX_AGE
    )


def clean_text(text: str, limit: int = MAX_NAME_LENGTH) -> str:
    """Plain, capped text: HTML tags and control characters removed (scraped text is untrusted)."""
    without_tags = re.sub(r"<[^>]*>", " ", text)
    visible = "".join(c for c in without_tags if not unicodedata.category(c).startswith("C"))
    return " ".join(visible.split())[:limit]
