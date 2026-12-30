"""The live check inside the agent's tools, with a scripted shop (feature 31, slice 2)."""

import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError
from test_agent_api import answer, ask, call, find, last_result, play

from app.adapters.db.shop_lock import shop_is_free, whole_shop
from app.domain.routine_rules import Category
from app.reference.sample_catalogue import SAMPLE_PRODUCTS, sample_url
from app.services.catalogue_service import FetchedProduct
from app.services.live_check import PageGone, ShopDown

pytestmark = pytest.mark.usefixtures("catalogue")
SAMPLES = {sample_url(p): p for p in SAMPLE_PRODUCTS}
Change = Callable[[FetchedProduct], FetchedProduct | None]


class ScriptedShop:
    """Every page is as saved, except what a test changes."""

    def __init__(self, app: FastAPI, change: Change = lambda page: page) -> None:
        self.asked: list[str] = []
        self.change = change
        with app.state.engine.begin() as db:
            db.execute(text("UPDATE products SET price_fetched_at = now() - interval '2 days'"))
        app.state.shop = self

    def read_one(self, url: str, category: Category, seconds: float) -> FetchedProduct | None:
        self.asked.append(url)
        s = SAMPLES[url]
        page = FetchedProduct(
            url, s.name, s.brand, category, s.price_bdt, s.in_stock, s.ingredients
        )
        return self.change(page)


def with_page(page: FetchedProduct, **changes: Any) -> FetchedProduct:
    return FetchedProduct(**{**page.__dict__, **changes})


@contextmanager
def whole_shop_or_none(engine: Engine) -> Iterator[bool]:
    """Whether a reload could start now, without waiting for ever."""
    with engine.connect() as db:
        db.execute(text("SET LOCAL lock_timeout = '200ms'"))
        try:
            db.execute(text("SELECT pg_advisory_xact_lock(3107)"))
            yield True
        except OperationalError:
            yield False


def down(_: FetchedProduct) -> FetchedProduct | None:
    raise ShopDown


def test_the_agent_gets_the_price_of_this_moment(app: FastAPI) -> None:
    client, script = play(app, find("MOISTURISER"), answer("Here.", 1))
    ScriptedShop(app, lambda page: with_page(page, price_bdt=777))
    body = ask(client).json()
    assert {p["price_bdt"] for p in last_result(script.seen[1])["products"]} == {777}
    assert body["searches"][0]["recommendations"][0]["product"]["price_bdt"] == 777
    assert "Checked 3 product pages on Skinnora just now" in body["steps"]


@pytest.mark.parametrize(
    "changes",
    [
        {"in_stock": False},
        {"price_bdt": 99_000},
        {"ingredient_text": None},
        {"ingredient_text": "Water, Glycerin, Parfum, Squalane, Panthenol, Betaine"},
    ],
    ids=["sold out", "too expensive", "no readable list", "now has what the user avoids"],
)
def test_a_product_that_no_longer_fits_is_replaced_without_a_reason(
    app: FastAPI, changes: dict[str, Any]
) -> None:
    client, script = play(app, find("MOISTURISER"), answer("Here.", 1))
    profile = client.get("/api/profile").json()["profile"]
    saved = client.put("/api/profile", json={**profile, "avoid_list": ["Parfum"]})
    assert saved.status_code == 200
    first: list[str] = []

    def change(page: FetchedProduct) -> FetchedProduct:
        first.append(page.source_url)
        return with_page(page, **changes) if page.source_url == first[0] else page

    shop = ScriptedShop(app, change)
    ask(client)
    result = last_result(script.seen[1])
    names = [p["name"] for p in result["products"]]
    assert len(names) == 3 and not any(SAMPLES[first[0]].name in name for name in names)
    assert len(shop.asked) == 4
    assert "avoid" not in json.dumps(result).lower() and "parfum" not in json.dumps(result).lower()


def test_a_page_that_is_gone_is_not_offered_in_the_next_question(app: FastAPI) -> None:
    client, _ = play(
        app, find("MOISTURISER"), answer("Here.", 1), find("MOISTURISER"), answer("Ok")
    )

    def change(page: FetchedProduct) -> FetchedProduct:
        if page.source_url == shop.asked[0]:
            raise PageGone
        return page

    shop = ScriptedShop(app, change)
    ask(client)
    ask(client)
    assert shop.asked.count(shop.asked[0]) == 1


def test_when_the_shop_is_down_saved_products_are_shown_with_their_date(app: FastAPI) -> None:
    client, script = play(app, find("MOISTURISER"), answer("Here.", 1))
    shop = ScriptedShop(app, down)
    body = ask(client).json()
    assert body["kind"] == "answer" and len(last_result(script.seen[1])["products"]) > 0
    assert any(
        s.startswith("Skinnora could not be reached. Prices are from ") for s in body["steps"]
    )
    assert len(shop.asked) == 1


def test_when_nothing_passes_the_live_check_the_agent_is_told_to_try_again(app: FastAPI) -> None:
    client, script = play(app, find("MOISTURISER"), answer("Nothing now."))
    ScriptedShop(app, lambda page: with_page(page, in_stock=False))
    ask(client)
    result = last_result(script.seen[1])
    assert result["products"] == [] and "at the shop just now" in result["note"]


def test_the_price_limit_counts_for_the_price_of_this_moment(app: FastAPI) -> None:
    client, script = play(app, find("MOISTURISER", max_price_bdt=1600), answer("Here."))
    ScriptedShop(app, lambda page: with_page(page, price_bdt=1700))
    ask(client)
    assert last_result(script.seen[1])["products"] == []


def test_a_named_product_is_checked_too(app: FastAPI) -> None:
    client, script = play(app, call("check_product", {"name": "Barrier Cream"}), answer("Ok."))
    shop = ScriptedShop(app, lambda page: with_page(page, price_bdt=1234))
    ask(client, "Is the Barrier Cream good?")
    assert last_result(script.seen[1])["price_bdt"] == 1234
    assert len(shop.asked) == 1


def test_a_named_product_that_is_sold_out_now_is_not_suggested(app: FastAPI) -> None:
    client, script = play(app, call("check_product", {"name": "Barrier Cream"}), answer("Ok."))
    ScriptedShop(app, lambda page: with_page(page, in_stock=False))
    ask(client, "Is the Barrier Cream good?")
    assert last_result(script.seen[1])["can_suggest"] is False


def test_the_cards_under_an_ingredient_answer_are_checked_too(app: FastAPI) -> None:
    client, _ = play(app, call("check_ingredient", {"name": "niacinamide"}))
    shop = ScriptedShop(app, lambda page: with_page(page, price_bdt=555))
    body = ask(client, "is niacinamide good for me?").json()
    prices = [r["product"]["price_bdt"] for s in body["searches"] for r in s["recommendations"]]
    assert prices and set(prices) == {555} and shop.asked


def test_with_the_sample_products_no_shop_is_asked(app: FastAPI) -> None:
    assert app.state.shop is None


def test_while_the_products_are_reloaded_no_page_is_opened(app: FastAPI) -> None:
    client, script = play(app, find("MOISTURISER"), answer("Here.", 1))
    shop = ScriptedShop(app)
    with whole_shop(app.state.engine):
        body = ask(client).json()
    assert shop.asked == [] and last_result(script.seen[1])["products"]
    assert any(step.startswith("The products are being reloaded") for step in body["steps"])


def test_questions_can_read_the_shop_together_but_not_next_to_a_reload(app: FastAPI) -> None:
    engine = app.state.engine
    with engine.connect() as one, engine.connect() as two:
        assert shop_is_free(one) and shop_is_free(two)
        with whole_shop_or_none(engine) as got:
            assert not got
    with whole_shop(engine), engine.connect() as one:
        assert not shop_is_free(one)


def test_the_best_of_each_kind_share_one_limit_of_pages(app: FastAPI) -> None:
    client, script = play(app, find("ANY"), answer("Here."))
    shop = ScriptedShop(app, lambda page: with_page(page, in_stock=False))
    ask(client, "something for acne")
    result = last_result(script.seen[1])
    assert len(shop.asked) == 5
    assert all(p["price_bdt"] for p in result["products"])  # saved ones when no page is left


def test_the_best_of_each_kind_when_the_shop_does_not_answer(app: FastAPI) -> None:
    client, script = play(app, find("ANY"), answer("Here.", 1, 2, 3))
    shop = ScriptedShop(app, down)
    body = ask(client, "something for acne").json()
    assert len(shop.asked) == 1 and len(last_result(script.seen[1])["products"]) == 3
    assert any("could not be reached" in step for step in body["steps"])


def test_the_best_of_each_kind_has_the_price_of_this_moment(app: FastAPI) -> None:
    client, script = play(app, find("ANY"), answer("Here.", 1, 2, 3))
    ScriptedShop(app, lambda page: with_page(page, price_bdt=777))
    body = ask(client, "something for acne").json()
    assert [p["price_bdt"] for p in last_result(script.seen[1])["products"]] == [777] * 3
    assert "Checked 3 product pages on Skinnora just now" in body["steps"]
