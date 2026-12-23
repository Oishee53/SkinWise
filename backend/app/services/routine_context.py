"""Shared reads for the routine, search, choose and start: entries, labels and constraints."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from app.domain.ingredient_matcher import tags_of
from app.domain.product import Product, normalise_product_name
from app.domain.product_filters import Constraints
from app.domain.records import RoutineItem
from app.domain.routine_item_rules import RoutineStatus
from app.domain.routine_rules import RoutineEntry
from app.domain.safety_outcome import EMPTY_EXCLUSIONS, Exclusions, StoredAssessment
from app.domain.safety_rules import HealthAnswers, caution_exclusions
from app.services.assessment_service import health_from_json
from app.services.ports import Repos

COUNTED = (RoutineStatus.IN_USE, RoutineStatus.PATCH_TESTING)


def item_label(item: RoutineItem, products: dict[UUID, Product]) -> str:
    if item.product_id is not None and item.product_id in products:
        return products[item.product_id].display_name
    return item.typed_name or "Unnamed product"


def item_names(item: RoutineItem, products: dict[UUID, Product]) -> tuple[str, ...]:
    """A catalogue product's current list wins over the copy made when it was added."""
    product = products.get(item.product_id) if item.product_id else None
    if product is not None and product.ingredients is not None:
        return product.ingredients
    return item.ingredient_names


def entry_of_item(item: RoutineItem, products: dict[UUID, Product]) -> RoutineEntry:
    product = products.get(item.product_id) if item.product_id else None
    known = item.ingredients_readable or (product is not None and product.ingredients is not None)
    return RoutineEntry(
        id=str(item.id),
        label=item_label(item, products),
        category=item.category,
        time_of_day=item.time_of_day,
        tags=tags_of(item_names(item, products)),
        known=known,
    )


def products_of(repos: Repos, items: Sequence[RoutineItem]) -> dict[UUID, Product]:
    return repos.products.get_many([item.product_id for item in items if item.product_id])


def health_of(record: StoredAssessment | None) -> HealthAnswers | None:
    if record is None or "health" not in record.answers:
        return None
    return health_from_json(record.answers["health"])


def exclusions_of(record: StoredAssessment | None) -> Exclusions:
    """What the newest assessment excludes, re-evaluated with the current rules."""
    health = health_of(record)
    return EMPTY_EXCLUSIONS if health is None else caution_exclusions(health)[1]


def constraints_for(
    repos: Repos,
    user_id: UUID,
    exclusions: Exclusions,
    avoid_texts: tuple[str, ...],
    budget_bdt: int,
    now: datetime,
) -> Constraints:
    excluded = repos.history.exclusions(user_id)
    reports = repos.history.reports(user_id)
    return Constraints(
        exclusions=exclusions,
        avoid_texts=avoid_texts,
        budget_bdt=budget_bdt,
        excluded_product_ids=frozenset(e.product_id for e in excluded if e.product_id),
        reported_product_ids=frozenset(r.product_id for r in reports if r.product_id),
        blocked_names=frozenset(
            [e.normalised_name for e in excluded if e.normalised_name]
            + [r.normalised_name for r in reports if r.normalised_name]
        ),
        now=now,
    )


def typed_key(name: str | None) -> str | None:
    return normalise_product_name(name) if name else None
