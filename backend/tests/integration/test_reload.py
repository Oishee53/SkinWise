"""The automatic reload on the real database, with a scripted shop. Nothing calls Skinnora."""

import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from sqlalchemy import Engine, text

from app.adapters.db.product_repository import SqlProductRepository
from app.domain.routine_rules import Category
from app.reload import one_round
from app.services.catalogue_service import FetchedProduct

NOW = datetime.now(UTC)
URL = "https://www.skinnora.com/product/reload-test/"


def shop_product(price: int = 900) -> FetchedProduct:
    names = "Water, Glycerin, Niacinamide, Panthenol, Butylene Glycol, Zinc Oxide"
    return FetchedProduct(URL, "COSRX Reload Test", "COSRX", Category.SUNSCREEN, price, True, names)


@pytest.fixture
def engine(app: FastAPI) -> Iterator[Engine]:
    found: Engine = app.state.engine
    clean = text("DELETE FROM products WHERE source_url NOT LIKE 'sample://%'")
    with found.begin() as db:
        db.execute(clean)
    yield found
    with found.begin() as db:
        db.execute(clean)


def saved_price(engine: Engine) -> int | None:
    with engine.connect() as db:
        product = SqlProductRepository(db).get_by_url(URL)
    return product.price_bdt if product else None


def test_an_empty_catalogue_is_filled_and_samples_are_not_offered(
    engine: Engine, catalogue: None
) -> None:
    one_round(engine, lambda: [shop_product()], NOW)
    assert saved_price(engine) == 900
    with engine.connect() as db:
        assert not SqlProductRepository(db).has_samples()


def test_a_fresh_catalogue_does_not_ask_the_shop(engine: Engine) -> None:
    one_round(engine, lambda: [shop_product()], NOW)

    def never() -> list[FetchedProduct]:
        raise AssertionError("the shop was asked")

    one_round(engine, never, NOW + timedelta(hours=23))


def test_after_a_day_the_new_price_is_saved(engine: Engine) -> None:
    one_round(engine, lambda: [shop_product()], NOW - timedelta(days=1))
    one_round(engine, lambda: [shop_product(750)], NOW)
    assert saved_price(engine) == 750


def test_when_the_shop_gives_nothing_the_old_products_stay(engine: Engine) -> None:
    one_round(engine, lambda: [shop_product()], NOW - timedelta(days=2))
    one_round(engine, list, NOW)
    assert saved_price(engine) == 900


def test_a_failure_is_logged_without_its_text_and_does_not_stop_the_next_round(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    def broken() -> list[FetchedProduct]:
        raise RuntimeError("secret-looking text")

    one_round(engine, lambda: [shop_product()], NOW - timedelta(days=2))
    with caplog.at_level(logging.DEBUG):
        one_round(engine, broken, NOW)
    assert "RuntimeError" in caplog.text and "secret-looking" not in caplog.text
    assert saved_price(engine) == 900
    one_round(engine, lambda: [shop_product(800)], NOW)
    assert saved_price(engine) == 800
