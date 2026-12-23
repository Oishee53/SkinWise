"""A polite fetcher for skinnora.com (slice 4a). Only used by `python -m app.seed` with
PRODUCT_SOURCE=skinnora; tests never call it.

Rules (doc 05, Security): https to skinnora.com only (url_guard), robots.txt obeyed, one request
per SCRAPE_MIN_INTERVAL_SECONDS, 10 s time-out, 2 MB per page, at most 60 product pages per
category. Product data is read from the page's JSON-LD Product block; the ingredient list from
the section labelled "Ingredients". Every scraped string is untrusted and is cleaned on store.

DRAFT: the category addresses and the page layout must be checked against the real shop by the
owner before the first real run (the site could not be inspected while building).
"""

import json
import logging
import re
import time
import urllib.request
import urllib.robotparser
from collections.abc import Iterator
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

from app.domain.routine_rules import Category
from app.domain.url_guard import is_allowed_url
from app.services.catalogue_service import FetchedProduct

logger = logging.getLogger("skinwise")

BASE = "https://www.skinnora.com"
CATEGORY_PAGES: dict[Category, str] = {  # DRAFT
    Category.CLEANSER: f"{BASE}/product-category/cleanser/",
    Category.MOISTURISER: f"{BASE}/product-category/moisturizer/",
    Category.SUNSCREEN: f"{BASE}/product-category/sunscreen/",
    Category.TARGETED: f"{BASE}/product-category/serum/",
}
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 10
MAX_PRODUCTS_PER_CATEGORY = 60
_PRODUCT_LINK = re.compile(r"/product/[a-z0-9-]+/?$")


class _Page(HTMLParser):
    """Collects links, JSON-LD blocks and the text after an "Ingredients" heading."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.json_ld: list[str] = []
        self.ingredients: str | None = None
        self._in_ld = False
        self._after_label = False
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self.links.append(values["href"] or "")
        if tag == "script" and values.get("type") == "application/ld+json":
            self._in_ld = True
            self._buffer = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_ld:
            self.json_ld.append("".join(self._buffer))
            self._in_ld = False

    def handle_data(self, data: str) -> None:
        if self._in_ld:
            self._buffer.append(data)
            return
        text = data.strip()
        if not text:
            return
        if self._after_label and self.ingredients is None and len(text) > 20:
            self.ingredients = text
            self._after_label = False
        elif text.rstrip(":").casefold() in {"ingredients", "full ingredients", "ingredient"}:
            self._after_label = True
        elif text.casefold().startswith("ingredients:") and len(text) > 30:
            self.ingredients = self.ingredients or text


class SkinnoraFetcher:
    def __init__(self, user_agent: str, min_interval: float) -> None:
        self._user_agent = user_agent
        self._interval = max(1.0, min_interval)
        self._last = 0.0
        self._robots = urllib.robotparser.RobotFileParser()

    def products(self) -> Iterator[FetchedProduct]:
        robots = self._get(f"{BASE}/robots.txt", check_robots=False)
        self._robots.parse((robots or "").splitlines())
        for category, page_url in CATEGORY_PAGES.items():
            html = self._get(page_url)
            if html is None:
                continue
            page = _parse(html)
            links = list(
                dict.fromkeys(
                    urljoin(page_url, link).split("#")[0]
                    for link in page.links
                    if _PRODUCT_LINK.search(urlsplit(urljoin(page_url, link)).path)
                )
            )
            for url in links[:MAX_PRODUCTS_PER_CATEGORY]:
                product = self._product(url, category)
                if product is not None:
                    yield product

    def _product(self, url: str, category: Category) -> FetchedProduct | None:
        html = self._get(url)
        if html is None:
            return None
        page = _parse(html)
        data = _product_json(page.json_ld)
        if data is None:
            return None
        brand = data.get("brand")
        brand_name = brand.get("name") if isinstance(brand, dict) else brand
        offers = data.get("offers")
        offer = offers[0] if isinstance(offers, list) and offers else offers
        price: int | None = None
        in_stock: bool | None = None
        if isinstance(offer, dict):
            try:
                price = round(float(str(offer.get("price", ""))))
            except ValueError:
                price = None
            availability = str(offer.get("availability", ""))
            in_stock = "InStock" in availability if availability else None
        if not isinstance(data.get("name"), str) or not isinstance(brand_name, str):
            return None
        return FetchedProduct(
            source_url=url,
            name=data["name"],
            brand=brand_name,
            category=category,
            price_bdt=price,
            in_stock=in_stock,
            ingredient_text=page.ingredients,
        )

    def _get(self, url: str, check_robots: bool = True) -> str | None:
        if not is_allowed_url(url):
            logger.warning("fetch refused: address not allowed")
            return None
        if check_robots and not self._robots.can_fetch(self._user_agent, url):
            return None
        wait = self._last + self._interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        request = urllib.request.Request(url, headers={"User-Agent": self._user_agent})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
                if not is_allowed_url(response.geturl()):
                    return None
                body: bytes = response.read(MAX_BYTES + 1)
        except (OSError, ValueError):
            logger.warning("fetch failed")
            return None
        if len(body) > MAX_BYTES:
            return None
        return body.decode("utf-8", errors="replace")


def _parse(html: str) -> _Page:
    page = _Page()
    page.feed(html)
    return page


def _product_json(blocks: list[str]) -> dict[str, Any] | None:
    for block in blocks:
        try:
            data = json.loads(block)
        except ValueError:
            continue
        candidates = data.get("@graph", [data]) if isinstance(data, dict) else data
        for item in candidates if isinstance(candidates, list) else []:
            if isinstance(item, dict) and item.get("@type") == "Product":
                return item
    return None
