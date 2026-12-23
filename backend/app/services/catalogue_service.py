"""Loading the product catalogue (slice 4a): the sample fixture or a polite Skinnora fetch.

Both paths store products the same way: the label text is parsed by the fixed parser, and an
unreadable list is stored as no list (the product then never passes the safety filter).
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Protocol

from app.domain.ingredient_parser import ListTooLong, parse_list
from app.domain.product import clean_text
from app.domain.routine_rules import Category
from app.reference.sample_catalogue import SAMPLE_PRODUCTS, sample_url

logger = logging.getLogger("skinwise")


@dataclass(frozen=True)
class FetchedProduct:
    source_url: str
    name: str
    brand: str
    category: Category
    price_bdt: int | None
    in_stock: bool | None
    ingredient_text: str | None


class CatalogueStore(Protocol):
    def upsert(
        self,
        *,
        source_url: str,
        name: str,
        brand: str,
        category: Category,
        price_bdt: int | None,
        in_stock: bool | None,
        ingredient_text: str | None,
        ingredients: list[str] | None,
        fetched_at: datetime,
    ) -> None: ...


def readable_names(text: str | None) -> list[str] | None:
    if not text:
        return None
    try:
        parsed = parse_list(text)
    except ListTooLong:
        return None
    return list(parsed.names) if parsed.readable else None


def store(products: Iterable[FetchedProduct], target: CatalogueStore, now: datetime) -> int:
    count = 0
    for product in products:
        if product.price_bdt is not None and product.price_bdt <= 0:
            product = replace(product, price_bdt=None)
        target.upsert(
            source_url=product.source_url,
            name=clean_text(product.name, 200),
            brand=clean_text(product.brand, 100),
            category=product.category,
            price_bdt=product.price_bdt,
            in_stock=product.in_stock,
            ingredient_text=product.ingredient_text,
            ingredients=readable_names(product.ingredient_text),
            fetched_at=now,
        )
        count += 1
    logger.info("catalogue stored (products=%d)", count)
    return count


def sample_products() -> list[FetchedProduct]:
    return [
        FetchedProduct(
            source_url=sample_url(p),
            name=p.name,
            brand=p.brand,
            category=p.category,
            price_bdt=p.price_bdt,
            in_stock=p.in_stock,
            ingredient_text=p.ingredients,
        )
        for p in SAMPLE_PRODUCTS
    ]
