"""A polite reader for skinnora.com (slice 4a, rewritten for the real pages on 2026-12-24). Used
by the reload, and for single pages while a user waits (feature 31). Only with
PRODUCT_SOURCE=skinnora; tests use saved pages.

Rules (doc 05, Security): https to skinnora.com only (url_guard), robots.txt obeyed, one request
per SCRAPE_MIN_INTERVAL_SECONDS, 10 s time-out, 2 MB per page. The whole category is read
(feature 33), up to a stop that a shop without an end would hit.
Name, price and stock come from the page's JSON-LD Product block. The brand is not in that block,
so it is read from the start of the name. The ingredient list is the whole "Ingredients" section:
a missed name could hide something the user must avoid. Scraped text is cleaned on store.
"""

import json
import logging
import re
import threading
import time
import urllib.request
import urllib.robotparser
from collections import Counter
from collections.abc import Iterator
from html import unescape
from html.parser import HTMLParser
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit

from app.domain.korean_brands import brand_in_name, from_brand
from app.domain.routine_rules import Category
from app.domain.url_guard import is_allowed_url
from app.services.catalogue_service import FetchedProduct, readable_names
from app.services.live_check import PageGone, ShopDown

logger = logging.getLogger("skinwise")

BASE = "https://www.skinnora.com"
_SKINCARE = f"{BASE}/product-category/skincare"
CATEGORY_PAGES: dict[Category, str] = {
    Category.CLEANSER: f"{_SKINCARE}/deep-cleansing-double-cleansing/",
    Category.SUNSCREEN: f"{_SKINCARE}/sun-protection/",
    Category.TARGETED: f"{_SKINCARE}/serum/",
    Category.MOISTURISER: f"{_SKINCARE}/cream-moisturizer/",
}
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 10
MAX_PRODUCTS_PER_CATEGORY = 400
MAX_LIST_PAGES = 30
ROBOTS_SECONDS = 24 * 3600  # then the rules are read again
_PRODUCT_LINK = re.compile(r"/product/([a-z0-9-]+)/?$")

# The shop's categories are mixed (a face foam is listed under creams), so the words in the
# address decide too: it must have a word of the first kind and none of the second.
_NOT_FACE = r"hand|foot|body|eye|eyes|lip|lips|hair|scalp|shampoo|baby|lash|brow"
_BUNDLE = r"kit|set|combo|bundle|duo|pack|refill|travel"
_KINDS: dict[Category, tuple[str, str]] = {
    Category.CLEANSER: (
        r"cleanser|cleansing|foam|wash",
        r"oil|balm|cleansing-water|micellar|tissue|peel|peeling|scrub|pad|pads|remover|mask|sun|spf",
    ),
    Category.SUNSCREEN: (
        r"sun|sunscreen|sunblock|spf|spf\d+|uv",
        r"cushion|foundation|bb|cc|cleanser|cleansing",
    ),
    Category.TARGETED: (
        r"serum|ampoule|essence|booster|shot",
        r"sun|sunscreen|spf|spf\d+|cleanser|cleansing|foam|toner|mask|pad|pads|cream|mist",
    ),
    Category.MOISTURISER: (
        r"cream|moisturizer|moisturiser|lotion|emulsion",
        r"sun|sunscreen|spf|spf\d+|cleanser|cleansing|foam|serum|ampoule|mask|bb|cc|peel|toner",
    ),
}
# Samples and minis are cheapest, so they would fill every "lowest price first" result.
_SIZE = re.compile(r"(\d+)-?(?:ml|gm|g)\b")
_MIN_SIZE = {
    Category.CLEANSER: 80,
    Category.SUNSCREEN: 30,
    Category.TARGETED: 15,
    Category.MOISTURISER: 30,
}


def is_right_kind(slug: str, category: Category) -> bool:
    must, never = _KINDS[category]
    if not re.search(rf"\b(?:{must})\b", slug):
        return False
    if re.search(rf"\b(?:{never}|{_NOT_FACE}|{_BUNDLE})\b", slug):
        return False
    sizes = [int(size) for size in _SIZE.findall(slug)]
    is_stick = re.search(r"\bstick\b", slug) is not None
    return is_stick or not sizes or max(sizes) >= _MIN_SIZE[category]


_BLOCK_TAGS = frozenset({"p", "br", "div", "li", "ul", "ol", "tr", "h2", "h3", "h4", "h5"})
_LIST_STARTS = re.compile(r"\bingredients?\s*(?:\([^)]*\))?\s*:\s*", re.IGNORECASE)
_LEFT_OUT = re.compile(r"\b(?:without|free from|free of|leave out|no added)\b", re.IGNORECASE)
# Shorter lists on the shop's pages name the main ingredients only.
MIN_SHOP_NAMES = 10


def _without_intro(text: str) -> str:
    """Drops a sentence before "ingredients:", but never anything that could be ingredients: an
    "active ingredients" part before the rest is kept."""
    start = _LIST_STARTS.search(text)
    if start is None:
        return text
    before, after = text[: start.start()], text[start.end() :]
    if "," not in before or _LEFT_OUT.search(before):
        return after
    return f"{before}\n{after}"


def _is_full(text: str | None) -> bool:
    names = readable_names(text)
    return names is not None and len(names) >= MIN_SHOP_NAMES


class Page(HTMLParser):
    """Collects the links of the main part, the JSON-LD blocks and the "Ingredients" section."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.json_ld: list[str] = []
        self._in_main = False
        self._in_ld = False
        self._buffer: list[str] = []
        self._after_label = False
        self._depth = 0  # open <div>s inside the section being read; 0 means not reading
        self._section: list[str] = []

    @property
    def ingredients(self) -> str | None:
        lines = (" ".join(line.split()) for line in "".join(self._section).split("\n"))
        text = _without_intro("\n".join(line for line in lines if line))
        return text or None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "main":
            self._in_main = True
        if tag == "a" and self._in_main and values.get("href"):
            self.links.append(values["href"] or "")
        if tag == "script" and values.get("type") == "application/ld+json":
            self._in_ld = True
            self._buffer = []
        if self._depth:
            self._depth += tag == "div"
            if tag in _BLOCK_TAGS:
                self._section.append("\n")
        elif self._after_label and tag == "div":
            self._after_label = False
            self._depth = 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "main":
            self._in_main = False
        if tag == "script" and self._in_ld:
            self.json_ld.append("".join(self._buffer))
            self._in_ld = False
        if self._depth:
            self._depth -= tag == "div"
            if tag in _BLOCK_TAGS:
                self._section.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_ld:
            self._buffer.append(data)
        elif self._depth:
            self._section.append(re.sub(r"\s+", " ", data))
        elif not self._section and data.strip().rstrip(":").casefold() in {
            "ingredients",
            "full ingredients",
        }:
            self._after_label = True


class SkinnoraFetcher:
    def __init__(self, user_agent: str, min_interval: float) -> None:
        self._user_agent = user_agent
        self._interval = max(1.0, min_interval)
        self._last = 0.0
        self._robots = urllib.robotparser.RobotFileParser()
        self._robots_read: float | None = None
        self.lock = threading.Lock()  # users who wait at the same time share the interval
        self.skipped: Counter[str] = Counter()  # why product pages were not used

    def products(self) -> Iterator[FetchedProduct]:
        robots = self._get(f"{BASE}/robots.txt", check_robots=False)
        self._robots.parse((robots or "").splitlines())
        seen: set[str] = set()
        for category, address in CATEGORY_PAGES.items():
            for url in self._addresses(category, address, seen):
                product = self._product(url, category)
                if product is not None:
                    yield product

    def read_one(self, url: str, category: Category, seconds: float) -> FetchedProduct | None:
        """One product page while a user waits. Raises ShopDown or PageGone."""
        if not is_allowed_url(url):
            logger.warning("fetch refused: address not allowed")
            return None
        end = time.monotonic() + seconds
        if not self.lock.acquire(timeout=seconds):
            raise ShopDown
        try:
            self._read_robots(end)
            if not self._robots.can_fetch(self._user_agent, url):
                return None
            html = self._request(url, _time_left(end))
        except HTTPError as error:
            logger.warning("live check failed (status=%d)", error.code)
            raise (PageGone if error.code in (404, 410) else ShopDown) from None
        except (OSError, ValueError, HTTPException):
            logger.warning("live check failed")
            raise ShopDown from None
        finally:
            self.lock.release()
        return None if html is None else self._parsed(html, url, category)

    def _read_robots(self, end: float) -> None:
        now = time.monotonic()
        if self._robots_read is not None and now - self._robots_read < ROBOTS_SECONDS:
            return
        try:
            text = self._request(f"{BASE}/robots.txt", _time_left(end))
        except HTTPError:
            raise ShopDown from None  # not "page gone": without the rules nothing is opened
        if text is None:
            raise ShopDown
        self._robots = urllib.robotparser.RobotFileParser()
        self._robots.parse(text.splitlines())
        self._robots_read = now

    def _addresses(self, category: Category, address: str, seen: set[str]) -> list[str]:
        """Product addresses of one category that are worth opening, over several list pages."""
        found: list[str] = []
        for number in range(1, MAX_LIST_PAGES + 1):
            html = self._get(address if number == 1 else f"{address}page/{number}/")
            if html is None:
                break
            for link in parse_page(html).links:
                match = _PRODUCT_LINK.search(urlsplit(urljoin(address, link)).path)
                if match is None or match.group(1) in seen:
                    continue
                slug = match.group(1)
                if brand_in_name(slug) is None or not is_right_kind(slug, category):
                    continue
                seen.add(slug)
                found.append(f"{BASE}/product/{slug}/")
                if len(found) == MAX_PRODUCTS_PER_CATEGORY:
                    return found
        return found

    def _product(self, url: str, category: Category) -> FetchedProduct | None:
        html = self._get(url)
        if html is None:
            self.skipped["page not read"] += 1
            return None
        return self._parsed(html, url, category)

    def _parsed(self, html: str, url: str, category: Category) -> FetchedProduct | None:
        page = parse_page(html)
        data = _product_json(page.json_ld)
        if data is None or not isinstance(data.get("name"), str):
            self.skipped["no product data"] += 1
            return None
        name = unescape(data["name"])
        brand = brand_in_name(name)
        if brand is None and (listed := brand_in_name(urlsplit(url).path.split("/")[2])):
            name = from_brand(name, listed) or name
            brand = brand_in_name(name)
        if brand is None or _origin(data) not in (None, "korea", "south korea"):
            self.skipped["not a listed Korean brand"] += 1
            return None
        full = _is_full(page.ingredients)
        if not full:
            self.skipped["no full ingredient list (stored, never suggested)"] += 1
        offers = data.get("offers")
        offer = offers[0] if isinstance(offers, list) and offers else offers
        price: int | None = None
        in_stock: bool | None = None
        if isinstance(offer, dict):
            try:
                price = round(float(str(offer.get("price", ""))))
            except (ValueError, OverflowError):
                price = None
            availability = str(offer.get("availability", ""))
            in_stock = "InStock" in availability if availability else None
        return FetchedProduct(
            source_url=url,
            name=name,
            brand=brand,
            category=category,
            price_bdt=price,
            in_stock=in_stock,
            ingredient_text=page.ingredients if full else None,
        )

    def _get(self, url: str, check_robots: bool = True) -> str | None:
        if not is_allowed_url(url):
            logger.warning("fetch refused: address not allowed")
            return None
        if check_robots and not self._robots.can_fetch(self._user_agent, url):
            return None
        try:
            return self._request(url, TIMEOUT_SECONDS)
        except (OSError, ValueError, HTTPException):
            logger.warning("fetch failed")
            return None

    def _request(self, url: str, timeout: float) -> str | None:
        """Keeps the interval. None: another site or too large. A failure is raised."""
        wait = self._last + self._interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        request = urllib.request.Request(url, headers={"User-Agent": self._user_agent})
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            if not is_allowed_url(response.geturl()):
                return None
            body: bytes = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            return None
        return body.decode("utf-8", errors="replace")


def _time_left(end: float) -> float:
    left = end - time.monotonic()
    if left <= 0:
        raise ShopDown
    return min(left, TIMEOUT_SECONDS)


def parse_page(html: str) -> Page:
    page = Page()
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


def _origin(data: dict[str, Any]) -> str | None:
    """The country the shop states, in small letters, or None when it states none."""
    extra = data.get("additionalProperty")
    for item in extra if isinstance(extra, list) else []:
        if isinstance(item, dict) and item.get("name") == "pa_origin":
            return str(item.get("value", "")).strip().casefold() or None
    return None
