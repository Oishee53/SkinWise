"""Searches (feature C), choosing, patch tests and plans (slices 5a, 5b, 6a).

Every route that searches, chooses or starts depends on the safety gate."""

from dataclasses import asdict
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import (
    AiServiceDep,
    ConnectionDep,
    CurrentUser,
    GateDep,
    LiveCheckDep,
    ReposDep,
    utc_now,
)
from app.api.errors import error_responses
from app.api.schemas import ItemOut, ProductOut
from app.domain.records import RoutineItem, SearchMode, SearchStatus
from app.domain.routine_rules import Category, TimeOfDay
from app.services.choose_service import ChooseService
from app.services.ports import Repos
from app.services.routine_context import item_label, products_of
from app.services.routine_item_service import RoutineItemService
from app.services.search_service import SearchService, SearchView

router = APIRouter(prefix="/api")
ERRORS = error_responses(401, 403, 404, 409, 422)


class SearchIn(BaseModel):
    mode: SearchMode
    category: Category | None = None
    replaces_item_id: UUID | None = None


class MatchOut(BaseModel):
    """One ingredient and the concern it helps with, from the knowledge base."""

    need: str
    ingredient: str
    evidence: Literal["good", "some", "early"]
    low_amount: bool
    source: str


class RecommendationOut(BaseModel):
    id: UUID
    rank: int
    category: Category
    product: ProductOut
    reason: str
    reason_is_ai: bool
    cautions: list[str]
    ai_caution: str | None
    time_of_day: TimeOfDay | None
    matches: list[MatchOut]
    compatibility: str | None


class SearchOut(BaseModel):
    id: UUID
    mode: SearchMode
    category: Category | None
    replaces_item_id: UUID | None
    status: SearchStatus
    failure_reason: str | None
    ai_used: bool
    banners: list[str]
    compose_reason: str | None
    empty_slots: dict[str, str]
    agent_steps: list[str]
    expired: bool
    created_at: datetime
    recommendations: list[RecommendationOut]


def search_out(view: SearchView) -> SearchOut:
    now = utc_now()
    run = view.run
    return SearchOut(
        id=run.id,
        mode=run.mode,
        category=run.category,
        replaces_item_id=run.replaces_item_id,
        status=run.status,
        failure_reason=run.failure_reason,
        ai_used=run.ai_used,
        banners=list(run.banners),
        compose_reason=run.compose_reason,
        empty_slots=dict(run.empty_slots),
        agent_steps=list(run.agent_steps),
        expired=view.expired,
        created_at=run.created_at,
        recommendations=[
            RecommendationOut(
                id=rec.id,
                rank=rec.rank,
                category=rec.category,
                product=ProductOut.of(view.products[rec.product_id], now),
                reason=rec.reason,
                reason_is_ai=rec.reason_is_ai,
                cautions=list(rec.cautions),
                ai_caution=rec.ai_caution,
                time_of_day=rec.time_of_day,
                matches=[MatchOut.model_validate(asdict(match)) for match in rec.matches],
                compatibility=rec.compatibility,
            )
            for rec in view.recommendations
            if rec.product_id in view.products
        ],
    )


@router.post("/searches", status_code=201, responses=ERRORS)
def create_search(
    body: SearchIn,
    user: CurrentUser,
    gate: GateDep,
    repos: ReposDep,
    ai: AiServiceDep,
    live: LiveCheckDep,
    connection: ConnectionDep,
) -> SearchOut:
    service = SearchService(repos, ai, utc_now(), live)
    if body.mode is SearchMode.SCRATCH:
        view = service.scratch_search(user.id, gate)
    else:
        view = service.replace_search(user.id, gate, body.category, body.replaces_item_id)
    connection.commit()
    return search_out(view)


@router.get("/searches/{run_id}", responses=ERRORS)
def get_search(run_id: UUID, user: CurrentUser, repos: ReposDep, ai: AiServiceDep) -> SearchOut:
    return search_out(SearchService(repos, ai, utc_now()).get(user.id, run_id))


def _items_out(repos: Repos, items: list[RoutineItem]) -> list[ItemOut]:
    products = products_of(repos, items)
    now = utc_now()
    return [ItemOut.of(i, item_label(i, products), now) for i in items]


class ChooseIn(BaseModel):
    recommendation_id: UUID


@router.post("/routine-items/choose", status_code=201, responses=ERRORS)
def choose(
    body: ChooseIn,
    user: CurrentUser,
    gate: GateDep,
    repos: ReposDep,
    ai: AiServiceDep,
    connection: ConnectionDep,
) -> ItemOut:
    now = utc_now()
    service = ChooseService(repos, SearchService(repos, ai, now), now)
    item = service.choose(user.id, gate, body.recommendation_id)
    connection.commit()
    return _items_out(repos, [item])[0]


class PlanIn(BaseModel):
    search_id: UUID


@router.post("/routine-items/plan", status_code=201, responses=ERRORS)
def start_plan(
    body: PlanIn,
    user: CurrentUser,
    gate: GateDep,
    repos: ReposDep,
    ai: AiServiceDep,
    connection: ConnectionDep,
) -> list[ItemOut]:
    now = utc_now()
    service = ChooseService(repos, SearchService(repos, ai, now), now)
    items = service.start_plan(user.id, gate, body.search_id)
    connection.commit()
    return _items_out(repos, items)


class ExcludeIn(BaseModel):
    product_id: UUID


@router.post("/exclusions", status_code=204, responses=ERRORS)
def exclude(
    body: ExcludeIn, user: CurrentUser, repos: ReposDep, ai: AiServiceDep, connection: ConnectionDep
) -> None:
    """ "Don't suggest this again". Not gated: it only narrows future results."""
    now = utc_now()
    ChooseService(repos, SearchService(repos, ai, now), now).exclude(user.id, body.product_id)
    connection.commit()


@router.post("/routine-items/{item_id}/start-using", responses=ERRORS)
def start_using(
    item_id: UUID, user: CurrentUser, gate: GateDep, repos: ReposDep, connection: ConnectionDep
) -> ItemOut:
    item = RoutineItemService(repos, utc_now()).start_using(user.id, gate, item_id)
    connection.commit()
    return _items_out(repos, [item])[0]


class StopIn(BaseModel):
    did_not_suit: bool


@router.post("/routine-items/{item_id}/stop", responses=ERRORS)
def stop(
    item_id: UUID, body: StopIn, user: CurrentUser, repos: ReposDep, connection: ConnectionDep
) -> ItemOut:
    """Stopping is always allowed, also with the gate closed."""
    item = RoutineItemService(repos, utc_now()).stop(user.id, item_id, body.did_not_suit)
    connection.commit()
    return _items_out(repos, [item])[0]


@router.post("/plans/{plan_id}/start-next", responses=ERRORS)
def start_next(
    plan_id: UUID, user: CurrentUser, gate: GateDep, repos: ReposDep, connection: ConnectionDep
) -> ItemOut:
    item = RoutineItemService(repos, utc_now()).start_next(user.id, gate, plan_id)
    connection.commit()
    return _items_out(repos, [item])[0]
