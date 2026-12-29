"""Checking the best products at the shop while the user waits (feature 31, slice 2)."""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.domain.product import Product
from app.domain.routine_rules import Category
from app.services.catalogue_service import FetchedProduct
from app.services.live_check import LiveCheck, PageGone, ShopDown

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
Answer = Callable[[Product], FetchedProduct | None]


def product(name: str, age: timedelta = timedelta(days=2)) -> Product:
    url = f"https://www.skinnora.com/product/{name}/"
    seen = NOW - age
    kind = Category.SUNSCREEN
    return Product(uuid4(), url, name, "COSRX", kind, 900, True, ("Water",), seen, seen)


def page(item: Product, price: int = 900) -> FetchedProduct:
    return FetchedProduct(
        item.source_url, item.name, item.brand, item.category, price, True, "Water"
    )


class World:
    """A shop and a store in memory."""

    def __init__(self, *products: Product) -> None:
        self.stored = {p.source_url: p for p in products}
        self.asked: list[str] = []
        self.answers: dict[str, Answer] = {}
        self.time = 0.0
        self.seconds_a_page = 0.0
        self.live = LiveCheck(self, self.save, self.gone, NOW, clock=lambda: self.time)

    def read_one(self, url: str, category: Category, seconds: float) -> FetchedProduct | None:
        item = self.stored[url]
        self.asked.append(item.name)
        self.time += self.seconds_a_page
        return self.answers.get(item.name, page)(item)

    def save(self, fetched: FetchedProduct) -> None:
        old = self.stored[fetched.source_url]
        self.stored[old.source_url] = replace(
            old, price_bdt=fetched.price_bdt, price_fetched_at=NOW
        )

    def gone(self, url: str) -> None:
        self.stored[url] = replace(self.stored[url], in_stock=False, price_fetched_at=NOW)

    def passing(self) -> list[Product]:
        return [p for p in self.stored.values() if p.in_stock and (p.price_bdt or 0) <= 1000]

    def confirm(self) -> list[str]:
        start = list(self.stored.values())
        return [p.name for p in self.live.confirm(start, self.passing)]


def down(_: Product) -> FetchedProduct | None:
    raise ShopDown


def gone(_: Product) -> FetchedProduct | None:
    raise PageGone


def test_three_are_confirmed_and_no_more_pages_are_opened() -> None:
    world = World(*map(product, "abcde"))
    assert world.confirm() == ["a", "b", "c"]
    assert world.asked == ["a", "b", "c"]


def test_one_that_no_longer_passes_or_is_gone_makes_room_for_the_next() -> None:
    world = World(*map(product, "abcde"))
    world.answers = {"a": lambda p: page(p, 2000), "c": gone}
    assert world.confirm() == ["b", "d", "e"]
    assert not world.live.down


def test_a_page_that_cannot_be_used_is_not_confirmed() -> None:
    world = World(*map(product, "ab"))
    world.answers = {"a": lambda _: None}
    assert world.confirm() == ["b"]


def test_at_most_five_pages_are_opened_for_one_search() -> None:
    world = World(*map(product, "abcdefgh"))
    world.answers = dict.fromkeys("abcdefgh", gone)
    assert world.confirm() == []
    assert len(world.asked) == 5


def test_a_product_checked_in_the_last_hour_is_not_opened_again() -> None:
    world = World(product("a", timedelta(minutes=59)), product("b", timedelta(minutes=60)))
    assert world.confirm() == ["a", "b"]
    assert world.asked == ["b"]


def test_after_the_first_failure_the_shop_is_left_alone_for_this_question() -> None:
    world = World(*map(product, "abc"))
    world.answers = {"b": down}
    assert world.confirm() == ["a"]
    assert world.live.down
    assert world.confirm() == ["a"]
    assert world.asked == ["a", "b"]


def test_all_searches_of_one_question_share_ten_seconds() -> None:
    world = World(*map(product, "abcde"))
    world.answers = {"a": gone, "b": gone}
    world.seconds_a_page = 4.0
    assert world.confirm() == ["c"]  # 12 seconds are gone
    assert world.live.down
    assert world.asked == ["a", "b", "c"]
