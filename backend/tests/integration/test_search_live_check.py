"""The live check in the normal search and in a whole routine (feature 31, slice 3)."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_agent_api import ask, call, play
from test_agent_live_check import SAMPLES, ScriptedShop, down, with_page
from test_routine_journey import ready, replace_search

from app.domain.routine_rules import Category
from app.services.catalogue_service import FetchedProduct

pytestmark = pytest.mark.usefixtures("catalogue")
NOT_REACHED = "Skinnora could not be reached. Prices are from "


def scratch(client: TestClient) -> dict[str, Any]:
    response = client.post("/api/searches", json={"mode": "SCRATCH"})
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def shown(search: dict[str, Any]) -> dict[str, str]:
    return {r["category"]: r["product"]["name"] for r in search["recommendations"]}


def prices(search: dict[str, Any]) -> set[int]:
    return {r["product"]["price_bdt"] for r in search["recommendations"]}


def only_first(
    category: Category | None, **changes: Any
) -> Callable[[FetchedProduct], FetchedProduct]:
    """Changes the first page that is opened (of one category)."""
    first: list[str] = []

    def change(page: FetchedProduct) -> FetchedProduct:
        if category in (None, page.category) and not first:
            first.append(page.source_url)
        return with_page(page, **changes) if page.source_url in first else page

    return change


# The normal search


def test_a_search_shows_the_prices_of_this_moment(app: FastAPI) -> None:
    client = ready(app)
    shop = ScriptedShop(app, lambda page: with_page(page, price_bdt=777))
    search = replace_search(client, "MOISTURISER")
    assert prices(search) == {777} and len(shop.asked) == 3
    assert "Checked 3 product pages on Skinnora just now" in search["agent_steps"]


def test_a_sold_out_product_makes_room_for_the_next(app: FastAPI) -> None:
    client = ready(app)
    shop = ScriptedShop(app, only_first(None, in_stock=False))
    search = replace_search(client, "MOISTURISER")
    names = [r["product"]["name"] for r in search["recommendations"]]
    assert len(names) == 3 and len(shop.asked) == 4
    assert SAMPLES[shop.asked[0]].name not in names


def test_a_search_with_the_shop_down_shows_saved_products_and_their_date(app: FastAPI) -> None:
    client = ready(app)
    ScriptedShop(app, down)
    search = replace_search(client, "MOISTURISER")
    assert len(search["recommendations"]) == 3
    assert any(step.startswith(NOT_REACHED) for step in search["agent_steps"])


def test_when_every_page_is_sold_out_there_is_no_match(app: FastAPI) -> None:
    client = ready(app)
    ScriptedShop(app, lambda page: with_page(page, in_stock=False))
    search = replace_search(client, "MOISTURISER")
    assert (search["status"], search["recommendations"]) == ("NO_MATCH", [])


def test_a_reason_about_an_old_ingredient_list_is_not_shown(app: FastAPI) -> None:
    client = ready(app)
    assert replace_search(client, "MOISTURISER")["recommendations"][0]["reason_is_ai"]
    new_list = "Water, Glycerin, Butylene Glycol, Squalane, Panthenol, Allantoin, Carbomer"
    ScriptedShop(app, lambda page: with_page(page, ingredient_text=new_list))
    search = replace_search(client, "MOISTURISER")
    assert search["recommendations"]
    assert not any(r["reason_is_ai"] for r in search["recommendations"])


# A whole routine


def test_every_product_of_a_routine_is_checked(app: FastAPI) -> None:
    client = ready(app)
    before = scratch(client)
    shop = ScriptedShop(app, lambda page: with_page(page, price_bdt=777))
    search = scratch(client)
    assert shown(search) == shown(before) and prices(search) == {777}
    assert len(shop.asked) == 4
    assert "Checked 4 product pages on Skinnora just now" in search["agent_steps"]


@pytest.mark.parametrize("category", ["CLEANSER", "MOISTURISER", "SUNSCREEN", "TARGETED"])
def test_one_that_no_longer_passes_is_replaced_and_the_others_stay(
    app: FastAPI, category: str
) -> None:
    client = ready(app)
    before = shown(scratch(client))
    shop = ScriptedShop(app, only_first(Category(category), in_stock=False))
    search = scratch(client)
    after = shown(search)
    assert after[category] != before[category]
    assert {c for c in before if after.get(c) != before[c]} == {category}
    assert len(shop.asked) == 5
    assert search["compose_reason"] is None  # it was about the first set
    assert any("so code chose another set" in step for step in search["agent_steps"])


def test_a_new_ingredient_that_clashes_never_gives_a_set_that_breaks_a_rule(app: FastAPI) -> None:
    client = ready(app)
    base = "Water, Glycerin, Butylene Glycol, Panthenol, Allantoin, Carbomer"
    strong = {Category.MOISTURISER: "Retinol", Category.TARGETED: "Glycolic Acid"}
    ScriptedShop(
        app,
        lambda page: (
            with_page(page, ingredient_text=f"{base}, {strong[page.category]}")
            if page.category in strong
            else page
        ),
    )
    search = scratch(client)
    assert search["recommendations"]
    started = client.post("/api/routine-items/plan", json={"search_id": search["id"]})
    assert started.status_code == 201, started.text


def test_a_routine_with_the_shop_down_is_made_of_saved_products(app: FastAPI) -> None:
    client = ready(app)
    before = scratch(client)
    shop = ScriptedShop(app, down)
    search = scratch(client)
    assert shown(search) == shown(before) and len(shop.asked) == 1
    assert search["compose_reason"] == before["compose_reason"]
    assert any(step.startswith(NOT_REACHED) for step in search["agent_steps"])


def test_a_routine_never_opens_more_than_five_pages_and_says_what_was_not_checked(
    app: FastAPI,
) -> None:
    client = ready(app)
    shop = ScriptedShop(app, lambda page: with_page(page, in_stock=False))
    search = scratch(client)
    assert len(shop.asked) == 5
    sold_out = {SAMPLES[url].name for url in shop.asked}
    assert sold_out.isdisjoint(shown(search).values())
    assert any("Prices are from " in step for step in search["agent_steps"])


def test_a_routine_built_by_the_agent_is_checked_too(app: FastAPI) -> None:
    client, _ = play(app, call("build_routine"))
    ScriptedShop(app, lambda page: with_page(page, price_bdt=777))
    body = ask(client, "Which routine would my sister like?").json()
    assert prices(body["searches"][0]) == {777}
    assert "Checked 4 product pages on Skinnora just now" in body["steps"]
