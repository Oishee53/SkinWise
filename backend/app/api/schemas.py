"""Response shapes shared by the routine, search, reaction and check-in routes."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.domain.product import Product, ingredients_are_current, price_is_current
from app.domain.records import RoutineItem
from app.domain.routine_item_rules import ItemSource, RoutineStatus, patch_day, patch_test_done
from app.domain.routine_rules import Category, TimeOfDay
from app.reference.product_reviews import notes_for, other_shop_url
from app.reference.sample_catalogue import SAMPLE_URL_PREFIX


class ReviewOut(BaseModel):
    liked: bool
    who: str
    summary: str
    url: str


class ProductOut(BaseModel):
    id: UUID
    name: str
    brand: str
    category: Category
    price_bdt: int | None
    in_stock: bool | None
    has_ingredients: bool
    shop_url: str | None  # None for sample products
    other_shop_url: str | None  # the same product at SkincareBD; its price is not known
    reviews: list[ReviewOut]
    sample: bool
    price_current: bool
    ingredients_current: bool

    @classmethod
    def of(cls, product: Product, now: datetime) -> "ProductOut":
        sample = product.source_url.startswith(SAMPLE_URL_PREFIX)
        return cls(
            id=product.id,
            name=product.display_name,
            brand=product.brand,
            category=product.category,
            price_bdt=product.price_bdt,
            in_stock=product.in_stock,
            has_ingredients=product.ingredients is not None,
            shop_url=None if sample else product.source_url,
            other_shop_url=other_shop_url(product.source_url),
            reviews=[ReviewOut(**vars(note)) for note in notes_for(product.source_url)],
            sample=sample,
            price_current=price_is_current(product, now),
            ingredients_current=ingredients_are_current(product, now),
        )


class ItemOut(BaseModel):
    id: UUID
    label: str
    source: ItemSource
    category: Category
    time_of_day: TimeOfDay
    status: RoutineStatus
    product_id: UUID | None
    ingredients_readable: bool
    ingredient_count: int
    plan_id: UUID | None
    plan_order: int | None
    patch_started_at: datetime | None
    patch_day: int | None
    patch_done: bool
    in_use_since: datetime | None
    stopped_at: datetime | None
    replaces_item_id: UUID | None

    @classmethod
    def of(cls, item: RoutineItem, label: str, now: datetime) -> "ItemOut":
        testing = item.status is RoutineStatus.PATCH_TESTING and item.patch_started_at
        return cls(
            id=item.id,
            label=label,
            source=item.source,
            category=item.category,
            time_of_day=item.time_of_day,
            status=item.status,
            product_id=item.product_id,
            ingredients_readable=item.ingredients_readable,
            ingredient_count=len(item.ingredient_names),
            plan_id=item.plan_id,
            plan_order=item.plan_order,
            patch_started_at=item.patch_started_at,
            patch_day=patch_day(item.patch_started_at, now)
            if testing and item.patch_started_at
            else None,
            patch_done=bool(
                testing and item.patch_started_at and patch_test_done(item.patch_started_at, now)
            ),
            in_use_since=item.in_use_since,
            stopped_at=item.stopped_at,
            replaces_item_id=item.replaces_item_id,
        )
