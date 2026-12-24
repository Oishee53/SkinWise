"""Review notes and second-shop links: every one must have a real, checkable source."""

from urllib.parse import urlsplit

import pytest

from app.reference.product_reviews import (
    OTHER_SHOP_SLUGS,
    REVIEWS,
    Note,
    ProductReviews,
    notes_for,
    other_shop_url,
)

SHOP = "https://www.skinnora.com/product/"


def test_reviews_without_a_source_page_are_refused() -> None:
    with pytest.raises(ValueError, match="source"):
        ProductReviews(source="", liked=(Note("Light."),))


def test_reviews_without_any_note_are_refused() -> None:
    with pytest.raises(ValueError, match="note"):
        ProductReviews(source="CSRX001")


@pytest.mark.parametrize("bad", ["", "  ", "x" * 201])
def test_an_empty_or_very_long_summary_is_refused(bad: str) -> None:
    with pytest.raises(ValueError, match="summary"):
        Note(bad)


@pytest.mark.parametrize(
    "url",
    [
        "sample://gentle-gel-cleanser",
        f"{SHOP}no-such-product/",
        "https://evil.example/product/cosrx-low-ph-good-morning-gel-cleanser-150ml/",
        "",
    ],
)
def test_other_addresses_have_no_notes_and_no_second_link(url: str) -> None:
    assert notes_for(url) == ()
    assert other_shop_url(url) is None


def test_every_note_links_to_its_page_and_says_who_wrote_it() -> None:
    for slug in REVIEWS:
        notes = notes_for(f"{SHOP}{slug}/")
        assert notes, slug
        for note in notes:
            parts = urlsplit(note.url)
            assert (parts.scheme, parts.hostname) == ("https", "www.reviews.co.uk")
            assert parts.path.startswith("/product-reviews/store/skinsider-co-uk/")
            assert note.who and note.summary


def test_a_buyer_the_site_did_not_verify_is_not_called_verified() -> None:
    notes = notes_for(f"{SHOP}cosrx-low-ph-good-morning-gel-cleanser-150ml/")
    assert {note.liked for note in notes} == {True, False}
    assert all("not verified" in note.who for note in notes if not note.liked)


def test_second_shop_links_only_go_to_product_pages_of_that_shop() -> None:
    for slug in OTHER_SHOP_SLUGS:
        url = other_shop_url(f"{SHOP}{slug}/")
        assert url is not None
        parts = urlsplit(url)
        assert (parts.scheme, parts.hostname) == ("https", "skincarebd.com")
        assert parts.path.startswith("/product/") and not parts.query
