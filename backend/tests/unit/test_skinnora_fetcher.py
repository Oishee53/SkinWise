"""The Skinnora reader on saved, shortened pages. Nothing here opens a network connection."""

import json
import time
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from itertools import pairwise
from urllib.error import HTTPError

import pytest

from app.adapters.skinnora import BASE, CATEGORY_PAGES, SkinnoraFetcher, is_right_kind, parse_page
from app.domain.korean_brands import brand_in_name
from app.domain.routine_rules import Category
from app.services.catalogue_service import FetchedProduct, readable_names
from app.services.live_check import PageGone, ShopDown

FULL_LIST = "Water, Glycerin, Panthenol, Betaine, Salicylic Acid, Parfum"
LONG_LIST = f"{FULL_LIST}, Squalane, Allantoin, Carbomer, Arginine"
CREAM = f"{BASE}/product/cosrx-ceramide-cream-80ml/"


def product_page(
    name: str = "COSRX Ceramide Cream 80ml",
    panel: str | None = f"<p>{LONG_LIST}</p>",
    price: str | None = "1445.00",
    origin: str | None = "Korea",
) -> str:
    data: dict[str, object] = {"@type": "Product", "name": name}
    offer = {"@type": "Offer", "availability": "http://schema.org/InStock"}
    data["offers"] = offer | ({"price": price} if price else {})
    if origin:
        data["additionalProperty"] = [{"name": "pa_origin", "value": origin}]
    section = (
        ""
        if panel is None
        else '<h2><button><span>Ingredients</span><span class="icon"></span></button></h2>'
        f'<div class="sk-acc-panel" hidden><div class="inner"><div>{panel}</div></div></div>'
    )
    return (
        f'<script type="application/ld+json">{json.dumps({"@graph": [data]})}</script>'
        '<h2><button><span>Key Ingredients</span></button></h2><div class="sk-acc-panel">'
        "<p>Ceramide NP helps the skin barrier, and Panthenol soothes.</p></div>"
        f"{section}<p>Free delivery over 2000 taka, everywhere, every day.</p>"
    )


def list_page(*slugs: str) -> str:
    links = "".join(f'<a href="{BASE}/product/{slug}/">x</a>' for slug in slugs)
    menu = f'<a href="{BASE}/product/anua-menu-advert-cream-50ml/">advert</a>'
    return f"<nav>{menu}</nav><main>{links}</main><footer>{menu}</footer>"


class SavedPages(SkinnoraFetcher):
    def __init__(self, pages: Mapping[str, str]) -> None:
        super().__init__("Test/1", 1.0)
        self.pages = pages
        self.asked: list[str] = []

    def _get(self, url: str, check_robots: bool = True) -> str | None:
        self.asked.append(url)
        return self.pages.get(url)


# Ingredient lists: a missed name could hide something the user must avoid ------------------


@pytest.mark.parametrize(
    "panel",
    [
        "<p>Water, Glycerin, Panthenol, Betaine, <strong>Salicylic Acid</strong>, Parfum</p>",
        "<p>Water, Glycerin, Panthenol, Betaine,</p><p>Salicylic Acid, Parfum</p>",
        "Water, Glycerin, Panthenol,<br/>Betaine, <a href='#'>Salicylic Acid</a>,<br>Parfum",
        "<p>Water, Glycerin, Panthenol,\n Betaine, Salicylic\n Acid, Parfum</p>",
    ],
)
def test_the_whole_ingredient_section_is_read_not_only_its_first_piece(panel: str) -> None:
    names = readable_names(parse_page(product_page(panel=panel)).ingredients)
    assert names == ["Water", "Glycerin", "Panthenol", "Betaine", "Salicylic Acid", "Parfum"]


def test_words_before_the_list_are_dropped_so_the_first_ingredient_is_kept() -> None:
    panel = f"<p>We leave out parabens. Here is the complete list of ingredients: {FULL_LIST}</p>"
    names = readable_names(parse_page(product_page(panel=panel)).ingredients)
    assert names == FULL_LIST.split(", ")


def test_a_kit_with_two_lists_keeps_both() -> None:
    panel = f"<p>Ingredients: {FULL_LIST}</p><p>Serum ingredients: Water, Retinol, Squalane</p>"
    names = readable_names(parse_page(product_page(panel=panel)).ingredients)
    assert names is not None and "Retinol" in names and "Parfum" in names


def test_active_ingredients_named_before_the_other_ones_are_never_dropped() -> None:
    panel = f"<p>Active: Avobenzone 3%, Homosalate 7%. Inactive ingredients: {FULL_LIST}</p>"
    names = readable_names(parse_page(product_page(panel=panel)).ingredients)
    assert names is not None and "Homosalate 7%" in names and "Water" in names


def test_a_list_of_only_the_main_ingredients_is_stored_as_no_list() -> None:
    few = "<p>Snail Filtrate, Niacinamide, Adenosine, Collagen, Allantoin, Shea Butter</p>"
    [product] = fetch(product_page(panel=few))[0]
    assert getattr(product, "ingredient_text") is None  # noqa: B009


def test_key_ingredients_are_never_taken_for_the_full_list() -> None:
    assert parse_page(product_page(panel=None)).ingredients is None


def test_a_section_that_never_closes_is_not_readable() -> None:
    page = product_page().replace("</div></div></div>", "") + "word, " * 900
    assert readable_names(parse_page(page).ingredients) is None


# Brand and kind ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "brand"),
    [
        ("Cosrx The Ceramide Skin Barrier Moisturizer 80ml", "COSRX"),
        ("beauty-of-joseon-dynasty-cream-50g", "Beauty of Joseon"),
        ("AXIS-Y Dark Spot Correcting Glow Serum 50ml", "Axis-Y"),
        ("im-from-rice-cream", "I'm From"),
        ("eqqualberry-nad-peptide-boosting-serum-30ml", "Eqqualberry"),
        ("Mary & May Idebenone Serum", "Mary&May"),
        ("mary-may-6-peptide-complex-serum-30ml", "Mary&May"),
        ("beplain-mung-bean-pore-serum-30ml", "beplain"),
        ("Kaine Green Calm Aqua Cream", "Kaine"),
        ("A'PIEU Glycolic Acid Cream", "A'pieu"),
        ("carenel-anti-melasma-cica-cream-40ml", "Carenel"),
        ("fully-green-tomato-cream-90ml", "Fully"),
        ("w-skin-laboratory-triple-care-sun-cream", "W.Skin Laboratory"),
        ("jigott-whitening-uv-sun-block", "Jigott"),
        ("Nivea Sun Protect SPF50", None),
        ("cerave-foaming-facial-cleanser", None),
        ("Mary Kay Cream", None),
        ("Cosrxy Cream", None),
        ("", None),
    ],
)
def test_the_brand_is_read_from_the_start_of_the_name(name: str, brand: str | None) -> None:
    assert brand_in_name(name) == brand


@pytest.mark.parametrize(
    ("slug", "category", "right"),
    [
        ("cosrx-low-ph-good-morning-gel-cleanser-150ml", Category.CLEANSER, True),
        ("anua-heartleaf-pore-control-cleansing-oil-200ml", Category.CLEANSER, False),
        ("cosrx-low-ph-good-morning-gel-cleanser-50ml", Category.CLEANSER, False),
        ("rovectin-aqua-deep-cleansing-water-400ml", Category.CLEANSER, False),
        ("cosrx-low-ph-niacinamide-micellar-cleansing-water-400ml", Category.CLEANSER, False),
        ("3w-clinic-rose-water-cleansing-foam-100-ml", Category.CLEANSER, True),
        ("the-face-shop-rice-water-bright-cleansing-foam-150ml", Category.CLEANSER, True),
        ("the-face-shop-rice-water-bright-rich-cleansing-oil-150ml", Category.CLEANSER, False),
        ("skin1004-madagascar-centella-ampoule-foam-125ml", Category.MOISTURISER, False),
        ("purito-seoul-oat-in-calming-gel-cream-100ml", Category.MOISTURISER, True),
        ("isntree-hyaluronic-acid-watery-sun-gel-10ml", Category.SUNSCREEN, False),
        ("beauty-of-joseon-matte-sun-stick-mugwort-spf-50-pa-18g", Category.SUNSCREEN, True),
        ("anua-niacinamide-10-txa-4-serum-30ml", Category.TARGETED, True),
        ("anua-niacinamide-10-txa-4-serum-10ml", Category.TARGETED, False),
        ("some-by-mi-hair-serum-50ml", Category.TARGETED, False),
        ("some-by-mi-serum-and-cream-kit", Category.TARGETED, False),
    ],
)
def test_wrong_kinds_and_tiny_sizes_are_skipped(slug: str, category: Category, right: bool) -> None:
    assert is_right_kind(slug, category) is right


# Whole pages -------------------------------------------------------------------------------


def fetch(page: str) -> tuple[list[object], SavedPages]:
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    fetcher = SavedPages({listing: list_page("cosrx-ceramide-cream-80ml"), CREAM: page})
    return list(fetcher.products()), fetcher


def test_a_real_page_gives_name_brand_price_stock_and_list() -> None:
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    fetcher = SavedPages({listing: list_page("cosrx-ceramide-cream-80ml"), CREAM: product_page()})
    [product] = list(fetcher.products())
    assert (product.brand, product.price_bdt, product.in_stock) == ("COSRX", 1445, True)
    assert product.source_url == CREAM and product.category is Category.MOISTURISER
    assert readable_names(product.ingredient_text) is not None


def test_an_escaped_sign_in_the_name_is_shown_as_the_sign() -> None:
    [product] = fetch(product_page(name="Anua Snail &amp; Rice Cream 60ml"))[0]
    assert getattr(product, "name") == "Anua Snail & Rice Cream 60ml"  # noqa: B009


@pytest.mark.parametrize(
    ("slug", "written", "name", "brand"),
    [
        ("mary-may-gel-cream", "Mary &amp; May Gel Cream", "Mary & May Gel Cream", "Mary&May"),
        ("cosrx-rich-cream", "Remarkable COSRX Rich Cream", "COSRX Rich Cream", "COSRX"),
        ("mary-may-red-cream", "Hydrate with Mary &amp; May Red", "Mary & May Red", "Mary&May"),
    ],
)
def test_words_before_the_brand_do_not_hide_the_product(
    slug: str, written: str, name: str, brand: str
) -> None:
    """2026-12-30: 19 products were lost."""
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    page = product_page(name=written)
    fetcher = SavedPages({listing: list_page(slug), f"{BASE}/product/{slug}/": page})
    assert [(p.name, p.brand) for p in fetcher.products()] == [(name, brand)]


def test_a_page_without_a_price_keeps_the_price_unknown() -> None:
    [product] = fetch(product_page(price=None))[0]
    assert getattr(product, "price_bdt") is None  # noqa: B009


@pytest.mark.parametrize(
    "page",
    [
        product_page(name="Nivea Soft Cream 80ml"),
        product_page(origin="Germany"),
        "<html>no product data</html>",
    ],
)
def test_pages_we_cannot_use_are_skipped_and_counted(page: str) -> None:
    products, fetcher = fetch(page)
    assert products == []
    assert sum(fetcher.skipped.values()) == 1


def test_menu_links_and_other_brands_are_not_opened() -> None:
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    fetcher = SavedPages({listing: list_page("nivea-soft-cream-80ml")})
    assert list(fetcher.products()) == []
    assert not [url for url in fetcher.asked if "/product/" in url]


def test_further_list_pages_are_read_until_one_is_missing() -> None:
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    second = f"{BASE}/product/anua-rice-cream-60ml/"
    fetcher = SavedPages(
        {
            listing: list_page("cosrx-ceramide-cream-80ml"),
            f"{listing}page/2/": list_page("anua-rice-cream-60ml"),
            CREAM: product_page(),
            second: product_page(name="Anua Rice Cream 60ml"),
        }
    )
    assert [p.brand for p in fetcher.products()] == ["COSRX", "Anua"]
    assert f"{listing}page/3/" in fetcher.asked and f"{listing}page/4/" not in fetcher.asked


def test_a_shop_without_an_end_is_not_read_for_ever() -> None:
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    pages = {
        listing if n == 1 else f"{listing}page/{n}/": list_page(f"cosrx-cream-{n}-80ml")
        for n in range(1, 100)
    }
    fetcher = SavedPages(pages)
    assert list(fetcher.products()) == []
    assert 0 < sum("/page/" in url for url in fetcher.asked) < 40


def test_a_whole_category_is_read_not_only_the_first_sixty() -> None:
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    slugs = [f"cosrx-cream-no-{n}-80ml" for n in range(200)]
    pages = {f"{BASE}/product/{slug}/": product_page() for slug in slugs}
    fetcher = SavedPages({listing: list_page(*slugs), **pages})
    assert len(list(fetcher.products())) == 200


def test_a_product_listed_twice_is_loaded_once() -> None:
    slug = "cosrx-ceramide-cream-80ml"
    listing = CATEGORY_PAGES[Category.MOISTURISER]
    fetcher = SavedPages(
        {listing: list_page(slug), f"{listing}page/2/": list_page(slug), CREAM: product_page()}
    )
    assert len(list(fetcher.products())) == 1


# One product while a user waits (feature 31) ----------------------------------------------


class OnePage(SkinnoraFetcher):
    """Answers requests from a table. An exception in it is raised."""

    def __init__(self, page: str | Exception | None, robots: str | Exception = "") -> None:
        super().__init__("Test/1", 1.0)
        self.table = {f"{BASE}/robots.txt": robots, CREAM: page}
        self.asked: list[str] = []

    def _request(self, url: str, timeout: float) -> str | None:
        self.asked.append(url)
        answer = self.table[url]
        if isinstance(answer, Exception):
            raise answer
        return answer


def http_error(code: int) -> HTTPError:
    return HTTPError(CREAM, code, "", Message(), None)


def read(shop: SkinnoraFetcher, url: str = CREAM) -> FetchedProduct | None:
    return shop.read_one(url, Category.MOISTURISER, 10.0)


def test_one_page_is_read_and_the_robots_file_only_once() -> None:
    shop = OnePage(product_page())
    first, second = read(shop), read(shop)
    assert first is not None and first.price_bdt == 1445 and second == first
    assert shop.asked == [f"{BASE}/robots.txt", CREAM, CREAM]


@pytest.mark.parametrize("code", [404, 410])
def test_a_page_that_is_gone_is_told_apart(code: int) -> None:
    with pytest.raises(PageGone):
        read(OnePage(http_error(code)))


@pytest.mark.parametrize("problem", [http_error(403), http_error(429), http_error(503), OSError()])
def test_a_shop_that_refuses_or_fails_is_down(problem: Exception) -> None:
    with pytest.raises(ShopDown):
        read(OnePage(problem))


def test_without_the_robots_file_no_page_is_opened() -> None:
    shop = OnePage(product_page(), robots=OSError())
    with pytest.raises(ShopDown):
        read(shop)
    assert CREAM not in shop.asked


def test_a_page_the_shop_forbids_or_another_site_is_never_opened() -> None:
    forbidden = OnePage(product_page(), robots="User-agent: *\nDisallow: /product/")
    assert read(forbidden) is None
    other = OnePage(product_page())
    assert read(other, "https://evil.example/product/x/") is None
    assert CREAM not in forbidden.asked and other.asked == []


def test_two_users_at_once_still_give_one_request_a_second(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    times: list[float] = []

    class Reply:
        def __enter__(self) -> "Reply":
            return self

        def __exit__(self, *_: object) -> None: ...

        def geturl(self) -> str:
            return CREAM

        def read(self, _: int) -> bytes:
            return b""

    def urlopen(*_: object, **__: object) -> Reply:
        times.append(time.monotonic())
        return Reply()

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    shop = SkinnoraFetcher("Test/1", 1.0)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: read(shop), range(2)))
    gaps = [b - a for a, b in pairwise(times)]
    assert len(times) == 3 and min(gaps) > 0.95


def test_waiting_for_another_user_counts_as_time() -> None:
    shop = OnePage(product_page())
    with shop.lock, pytest.raises(ShopDown):
        shop.read_one(CREAM, Category.MOISTURISER, 0.05)
