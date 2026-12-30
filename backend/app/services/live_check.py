"""Checks the best products at the shop while the user waits (feature 31, D-40).

It only opens pages of products that are already saved. A fresh page is stored first, and then the
caller's fixed filters run again on the stored data: nothing here decides what fits a user.
"""

import time
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.domain.product import Product
from app.domain.routine_rules import Category
from app.services.catalogue_service import FetchedProduct

WANTED = 3
MAX_PAGES = 5  # for one search
MAX_SECONDS = 10.0  # for one question
FRESH_FOR = timedelta(hours=1)

NOT_REACHED = "Skinnora could not be reached"
NO_TIME = "There was no time to check every price on Skinnora"
RELOADING = "The products are being reloaded right now"


class ShopDown(Exception):
    """No answer, too slow or refused. The shop is left alone for the rest of the question."""


class PageGone(Exception):
    """The shop says this product page does not exist any more."""


class Shop(Protocol):
    def read_one(self, url: str, category: Category, seconds: float) -> FetchedProduct | None:
        """None: there is a page, but it cannot be used."""


def with_new_list(pool: Sequence[Product], shown: Sequence[Product]) -> set[UUID]:
    """Products whose ingredients changed: what the AI wrote about them no longer holds."""
    before = {p.id: p.ingredients for p in pool}
    return {p.id for p in shown if p.id in before and p.ingredients != before[p.id]}


class LiveCheck:
    """For one question."""

    def __init__(
        self,
        shop: Shop,
        save: Callable[[FetchedProduct], None],
        gone: Callable[[str], None],
        now: datetime,
        *,
        free: Callable[[], bool] = lambda: True,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._shop = shop
        self._save = save
        self._gone = gone
        self._now = now
        self._free = free
        self._clock = clock
        self._spent = 0.0
        self.problem: str | None = None  # why no more pages are opened
        self.opened = 0  # pages, in the newest search

    @property
    def down(self) -> bool:
        return self.problem is not None

    def confirm(
        self,
        ordered: Sequence[Product],
        passing: Callable[[], Sequence[Product]],
        wanted: int = WANTED,
    ) -> list[Product]:
        """The first products that pass with the data of this moment. `passing` reads the stored
        products and runs every filter."""
        self.opened = 0
        return self._first(ordered, passing, wanted)

    def _first(
        self, ordered: Sequence[Product], passing: Callable[[], Sequence[Product]], wanted: int
    ) -> list[Product]:
        confirmed: list[Product] = []
        for product in ordered:
            if len(confirmed) == wanted:
                break
            if not self.look(product):
                continue
            current = {p.id: p for p in passing()}
            if product.id in current:
                confirmed.append(current[product.id])
        return confirmed

    def best(
        self, pool: Sequence[Product], passing: Callable[[], Sequence[Product]], size: int
    ) -> tuple[list[Product], list[str]]:
        """The first of the pool that pass now, and what the user reads about it. When the shop
        cannot be asked, saved products fill the places."""
        size = min(size, WANTED)
        shown = self.confirm(pool, passing, size)
        if self.problem and len(shown) < size:
            ready, stored = {p.id for p in shown}, {p.id: p for p in passing()}
            saved = [stored[p.id] for p in pool if p.id in stored and p.id not in ready]
            shown += saved[: size - len(shown)]
        return shown, self.lines(shown)

    def first_of(
        self, pool: Sequence[Product], passing: Callable[[], Sequence[Product]], *, new: bool
    ) -> list[Product]:
        """For the best of each kind: one product, or none. All kinds together are one search,
        with one limit for the pages; `new` starts it."""
        if new:
            self.opened = 0
        if found := self._first(pool, passing, 1):
            return found
        if self.problem or self.opened == MAX_PAGES:
            stored = {p.id: p for p in passing()}
            return [stored[p.id] for p in pool if p.id in stored][:1]
        return []

    def lines(self, shown: Sequence[Product]) -> list[str]:
        """What the user reads under "What I did"."""
        lines = []
        old = [p.price_fetched_at for p in shown if not self._is_fresh(p) and p.price_fetched_at]
        if self.opened:
            pages = "page" if self.opened == 1 else "pages"
            lines.append(f"Checked {self.opened} product {pages} on Skinnora just now")
        elif shown and not old:
            lines.append("Prices were checked on Skinnora less than an hour ago")
        if old:
            oldest = min(old)
            why = self.problem or NO_TIME
            lines.append(f"{why}. Prices are from {oldest.day} {oldest:%B}")
        return lines

    def _is_fresh(self, product: Product) -> bool:
        seen = product.price_fetched_at
        return seen is not None and self._now - seen < FRESH_FOR

    def look(self, product: Product) -> bool | None:
        """True: the stored product is as the shop shows it. False: its page is gone or cannot be
        used. None: the shop was not asked, or did not answer."""
        if self._is_fresh(product):
            return True
        if self.problem or self.opened == MAX_PAGES:
            return None
        if self._spent >= MAX_SECONDS:
            self.problem = NO_TIME
            return None
        if not self._free():
            self.problem = RELOADING
            return None
        started = self._clock()
        try:
            page = self._shop.read_one(
                product.source_url, product.category, MAX_SECONDS - self._spent
            )
        except ShopDown:
            self.problem = NOT_REACHED
            return None
        except PageGone:
            self._gone(product.source_url)
            page = None
        finally:
            self._spent += self._clock() - started
        self.opened += 1
        if page is None:
            return False
        self._save(page)
        return True
