"""The user's current routine (slices 3a and 3b): add, list, remove and check."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.domain.current_product_warnings import CurrentItem, CurrentWarning, current_warnings
from app.domain.ingredient_matcher import is_listed
from app.domain.ingredient_parser import ListTooLong, parse_list
from app.domain.product import Product, clean_text
from app.domain.records import RoutineItem
from app.domain.routine_item_rules import ItemSource, RoutineStatus
from app.domain.routine_rules import Category, RoutineCheck, TimeOfDay, check_routine
from app.domain.safety_outcome import is_stop
from app.services.ports import Repos
from app.services.refusal import Refused, not_found
from app.services.routine_context import (
    COUNTED,
    entry_of_item,
    health_of,
    item_label,
    item_names,
    products_of,
)

MAX_OWN_PRODUCTS = 12
MAX_NAME = 100


@dataclass(frozen=True)
class AddResult:
    item: RoutineItem
    list_notice: str | None  # why a pasted list was not readable


@dataclass(frozen=True)
class WarningBasis:
    based_on: datetime | None
    note: str | None  # "answer the safety questions again" when there is nothing to base it on


@dataclass(frozen=True)
class RoutineView:
    items: list[RoutineItem]
    labels: dict[UUID, str]
    products: dict[UUID, Product]
    check: RoutineCheck
    warnings: tuple[CurrentWarning, ...]
    basis: WarningBasis


class RoutineService:
    def __init__(self, repos: Repos) -> None:
        self._repos = repos

    def add_own(
        self,
        user_id: UUID,
        category: Category,
        time_of_day: TimeOfDay,
        name: str | None,
        ingredient_text: str | None,
        product_id: UUID | None,
        now: datetime,
    ) -> AddResult:
        self._repos.routine.lock_user(user_id)
        if self._repos.routine.count_own(user_id) >= MAX_OWN_PRODUCTS:
            raise Refused(
                422, "too_many_products", "You can add at most 12 products.", "Remove one first."
            )
        product = self._repos.products.get(product_id) if product_id else None
        if product_id and product is None:
            raise not_found("That product")
        typed = clean_text(name or "", MAX_NAME) if product is None else None
        if product is None and not typed:
            raise Refused(
                422, "name_required", "Give the product a name (1 to 100 characters).", "Try again."
            )
        names, readable, notice = self._ingredients(product, ingredient_text)
        item = RoutineItem(
            id=uuid4(),
            user_id=user_id,
            source=ItemSource.OWN,
            category=category,
            time_of_day=time_of_day,
            product_id=product.id if product else None,
            typed_name=typed,
            ingredient_names=names,
            ingredients_readable=readable,
            status=RoutineStatus.IN_USE,
            created_at=now,
            in_use_since=now,
        )
        self._repos.routine.add(item)
        return AddResult(item, notice)

    def _ingredients(
        self, product: Product | None, text: str | None
    ) -> tuple[tuple[str, ...], bool, str | None]:
        if product is not None:
            if product.ingredients is None:
                return (), False, "We have no readable ingredient list for this product."
            return product.ingredients, True, None
        if not text or not text.strip():
            return (), False, None
        try:
            parsed = parse_list(text)
        except ListTooLong as error:
            raise Refused(422, "list_too_long", str(error), "Shorten the list.") from None
        if parsed.readable:
            return parsed.names, True, None
        # R-UNK-01: recognised names in a partial list still count in the clash rules.
        recognised = tuple(name for name in parsed.names if is_listed(name))
        return recognised, False, f"{parsed.reason} We saved the product as unknown."

    def remove(self, user_id: UUID, item_id: UUID) -> None:
        item = self._repos.routine.get(user_id, item_id)
        if item is None or item.source is not ItemSource.OWN:
            raise not_found("That product")
        self._repos.routine.delete(user_id, item_id)

    def view(self, user_id: UUID) -> RoutineView:
        items = self._repos.routine.for_user(user_id)
        products = products_of(self._repos, items)
        counted = [item for item in items if item.status in COUNTED]
        check = check_routine([entry_of_item(item, products) for item in counted])
        warnings, basis = self._warnings(user_id, counted, products)
        labels = {item.id: item_label(item, products) for item in items}
        return RoutineView(items, labels, products, check, warnings, basis)

    def _warnings(
        self, user_id: UUID, counted: list[RoutineItem], products: dict[UUID, Product]
    ) -> tuple[tuple[CurrentWarning, ...], WarningBasis]:
        """R-CUR-01 uses the newest assessment whatever its age (D-24)."""
        newest = self._repos.assessments.newest_with_health(user_id)
        latest = self._repos.assessments.newest(user_id)
        stored = self._repos.profiles.get(user_id)
        avoid = tuple(entry.text for entry in stored.profile.avoid_list) if stored else ()
        usable = newest is not None and not (latest is not None and is_stop(latest.outcome))
        health = health_of(newest) if usable else None
        current = [
            CurrentItem(
                id=str(item.id),
                label=item_label(item, products),
                names=item_names(item, products),
                known=entry_of_item(item, products).known,
            )
            for item in counted
        ]
        note = None if health is not None else "Answer the safety questions again to see these."
        based_on = newest.created_at if usable and newest else None
        return current_warnings(current, health, avoid), WarningBasis(based_on, note)
