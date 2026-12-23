"""My routine (feature B): own products, the routine check, catalogue look-up, ingredients."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.api.deps import ConnectionDep, CurrentUser, ReposDep, utc_now
from app.api.errors import error_responses
from app.api.schemas import ItemOut, ProductOut
from app.domain.ingredient_explainer import explain
from app.domain.routine_rules import Category, TimeOfDay
from app.domain.rule_registry import REGISTERED
from app.domain.safety_rules import RULES_BY_ID
from app.reference.ingredient_table import LOOKUP_LINKS
from app.services.refusal import not_found
from app.services.routine_service import RoutineService

router = APIRouter(prefix="/api")
ERRORS = error_responses(401, 404, 409, 422)


def rule_message(rule_id: str) -> str:
    if rule_id in REGISTERED:
        return REGISTERED[rule_id].message
    return RULES_BY_ID[rule_id].message


class FindingOut(BaseModel):
    rule_ids: list[str]
    item_ids: list[str]
    reasons: list[str]
    messages: list[str]
    blocking: bool


class WarningOut(BaseModel):
    item_id: str
    label: str
    rule_ids: list[str]
    reasons: list[str]


class RoutineOut(BaseModel):
    items: list[ItemOut]
    findings: list[FindingOut]
    unknown_item_ids: list[str]
    strong_active_allowed: bool
    offer_scratch: bool
    is_empty: bool
    warnings: list[WarningOut]
    warnings_based_on: datetime | None
    warnings_note: str | None
    sample_catalogue: bool


@router.get("/routine", responses=ERRORS)
def get_routine(user: CurrentUser, repos: ReposDep) -> RoutineOut:
    view = RoutineService(repos).view(user.id)
    now = utc_now()
    return RoutineOut(
        items=[ItemOut.of(item, view.labels[item.id], now) for item in view.items],
        findings=[
            FindingOut(
                rule_ids=list(f.rule_ids),
                item_ids=list(f.item_ids),
                reasons=list(f.reasons),
                messages=[rule_message(r) for r in f.rule_ids],
                blocking=f.blocking,
            )
            for f in view.check.findings
        ],
        unknown_item_ids=list(view.check.unknown_item_ids),
        strong_active_allowed=view.check.strong_active_allowed,
        offer_scratch=view.check.offer_scratch,
        is_empty=view.check.is_empty,
        warnings=[
            WarningOut(
                item_id=w.item_id, label=w.label, rule_ids=list(w.rule_ids), reasons=list(w.reasons)
            )
            for w in view.warnings
        ],
        warnings_based_on=view.basis.based_on,
        warnings_note=view.basis.note,
        sample_catalogue=repos.products.has_samples(),
    )


class OwnProductIn(BaseModel):
    category: Category
    time_of_day: TimeOfDay
    product_id: UUID | None = None
    name: str | None = Field(default=None, max_length=100)
    ingredient_text: str | None = Field(default=None, max_length=3000)


class AddOut(BaseModel):
    item: ItemOut
    list_notice: str | None


@router.post("/routine/own-products", status_code=201, responses=ERRORS)
def add_own_product(
    body: OwnProductIn, user: CurrentUser, repos: ReposDep, connection: ConnectionDep
) -> AddOut:
    now = utc_now()
    service = RoutineService(repos)
    result = service.add_own(
        user.id,
        body.category,
        body.time_of_day,
        body.name,
        body.ingredient_text,
        body.product_id,
        now,
    )
    connection.commit()
    label = service.view(user.id).labels[result.item.id]
    return AddOut(item=ItemOut.of(result.item, label, now), list_notice=result.list_notice)


@router.delete("/routine/own-products/{item_id}", status_code=204, responses=ERRORS)
def remove_own_product(
    item_id: UUID, user: CurrentUser, repos: ReposDep, connection: ConnectionDep
) -> None:
    RoutineService(repos).remove(user.id, item_id)
    connection.commit()


@router.get("/products", responses=ERRORS)
def find_products(
    user: CurrentUser,
    repos: ReposDep,
    name: Annotated[str, Query(min_length=2, max_length=100)],
) -> list[ProductOut]:
    now = utc_now()
    return [ProductOut.of(p, now) for p in repos.products.search_by_name(name)[:20]]


class IngredientOut(BaseModel):
    label_name: str
    does: str
    known: bool
    risk_note: str | None
    risk_source: str | None
    source: str | None
    tags: list[str]
    on_avoid_list: bool


class LookupLink(BaseModel):
    name: str
    url: str


class IngredientsOut(BaseModel):
    product: ProductOut | None
    label: str
    readable: bool
    ingredients: list[IngredientOut]
    lookup_links: list[LookupLink]
    note: str


INGREDIENT_NOTE = (
    "Explanations are general information, not medical advice. DRAFT wording, not yet reviewed."
)


def _ingredients_out(names: tuple[str, ...], avoid: tuple[str, ...]) -> list[IngredientOut]:
    return [IngredientOut(**e.__dict__ | {"tags": list(e.tags)}) for e in explain(names, avoid)]


def _avoid(repos: ReposDep, user_id: UUID) -> tuple[str, ...]:
    stored = repos.profiles.get(user_id)
    return tuple(e.text for e in stored.profile.avoid_list) if stored else ()


@router.get("/products/{product_id}/ingredients", responses=ERRORS)
def product_ingredients(product_id: UUID, user: CurrentUser, repos: ReposDep) -> IngredientsOut:
    product = repos.products.get(product_id)
    if product is None:
        raise not_found("That product")
    names = product.ingredients or ()
    return IngredientsOut(
        product=ProductOut.of(product, utc_now()),
        label=product.display_name,
        readable=product.ingredients is not None,
        ingredients=_ingredients_out(names, _avoid(repos, user.id)),
        lookup_links=[LookupLink(name=n, url=u) for n, u in LOOKUP_LINKS],
        note=INGREDIENT_NOTE,
    )


@router.get("/routine/items/{item_id}/ingredients", responses=ERRORS)
def item_ingredients(item_id: UUID, user: CurrentUser, repos: ReposDep) -> IngredientsOut:
    item = repos.routine.get(user.id, item_id)
    if item is None:
        raise not_found("That product")
    product = repos.products.get(item.product_id) if item.product_id else None
    names = product.ingredients or () if product else item.ingredient_names
    return IngredientsOut(
        product=ProductOut.of(product, utc_now()) if product else None,
        label=product.display_name if product else (item.typed_name or "Your product"),
        readable=item.ingredients_readable,
        ingredients=_ingredients_out(names, _avoid(repos, user.id)),
        lookup_links=[LookupLink(name=n, url=u) for n, u in LOOKUP_LINKS],
        note=INGREDIENT_NOTE,
    )
