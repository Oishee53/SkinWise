"""Simple requests are read without the AI; anything unclear is left alone."""

import pytest

from app.domain.request_words import SimpleRequest, concerns_in, names_a_kind, read_request
from app.domain.routine_rules import Category
from app.domain.skin_profile import Concern


@pytest.mark.parametrize(
    "message",
    [
        "",
        "hello",
        "how do I use my routine",
        "is my serum better than this sunscreen",
        "a routine under 5000 taka",
        "a serum from 800 taka",
        "a serum under 800 or under 900 taka",
        "a serum without niacinamide",
        "replace my cleanser",
        "a cleanser and a serum",
        "a sunscreen for my routine",
        "my face feels very strange, suggest a sunscreen",
        "a serum for my baby",
        "something for my baby with acne",
        "something under 900 taka",
        "সানস্ক্রিন",
    ],
)
def test_what_is_not_simple_is_left_alone(message: str) -> None:
    assert read_request(message) is None


C, G = Category, Concern


@pytest.mark.parametrize(
    ("message", "wanted"),
    [
        ("suggest me the routine", SimpleRequest(None, (), whole_routine=True)),
        ("Build a routine for acne", SimpleRequest(None, (G.BREAKOUTS,), whole_routine=True)),
        ("I want a serum for dark spots", SimpleRequest(C.TARGETED, (G.DARK_MARKS,))),
        ("suggest a face wash for oily skin", SimpleRequest(C.CLEANSER, (G.OILINESS,))),
        ("sunscreen please", SimpleRequest(C.SUNSCREEN, ())),
        (
            "a moisturizer for dry skin with fine lines",
            SimpleRequest(C.MOISTURISER, (G.FINE_LINES, G.DRYNESS)),
        ),
        # No kind named: the best of each kind.
        ("something for my dry, acne prone skin", SimpleRequest(None, (G.BREAKOUTS, G.DRYNESS))),
        (
            "suggest a product for acne under 900 taka",
            SimpleRequest(None, (G.BREAKOUTS,), 900),
        ),
    ],
)
def test_a_simple_request_is_read(message: str, wanted: SimpleRequest) -> None:
    assert read_request(message) == wanted


@pytest.mark.parametrize(
    ("message", "concerns"),
    [
        ("im a 23 year old. a product for my dry, acne prone skin", (G.BREAKOUTS, G.DRYNESS)),
        ("my skin is not oily but dry", (G.DRYNESS,)),
        ("I don't have acne, just wrinkles", (G.FINE_LINES,)),
        ("Show me more of these", ()),
    ],
)
def test_concerns_are_read_from_any_sentence(message: str, concerns: tuple[Concern, ...]) -> None:
    assert concerns_in(message) == concerns


@pytest.mark.parametrize(
    ("message", "kind"),
    [
        ("a cleanser", True),
        ("something to wash my face", True),
        ("a good cream", True),
        ("toner under 500", True),
        ("suggest me a skincare product for acne", False),
        ("what is the best for me", False),
    ],
)
def test_a_named_kind_of_product_is_seen(message: str, kind: bool) -> None:
    assert names_a_kind(message) is kind


@pytest.mark.parametrize(
    "price", ["under 2000 taka", "below 2,000 tk", "within BDT 2000", "under ৳2000"]
)
def test_a_highest_price_is_read(price: str) -> None:
    wanted = SimpleRequest(Category.TARGETED, (Concern.DARK_MARKS,), 2000)
    assert read_request(f"suggest a serum for dark spots {price}") == wanted
