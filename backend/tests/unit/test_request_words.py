"""Simple requests are read without the AI; anything unclear is left alone."""

import pytest

from app.domain.request_words import SimpleRequest, read_request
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
        "সানস্ক্রিন",
    ],
)
def test_what_is_not_simple_is_left_alone(message: str) -> None:
    assert read_request(message) is None


@pytest.mark.parametrize(
    ("message", "category", "concern"),
    [
        ("suggest me the routine", None, None),
        ("Build a routine for acne", None, Concern.BREAKOUTS),
        ("I want a serum for dark spots", Category.TARGETED, Concern.DARK_MARKS),
        ("suggest a face wash for oily skin", Category.CLEANSER, Concern.OILINESS),
        ("sunscreen please", Category.SUNSCREEN, None),
        ("a moisturizer for dry skin with fine lines", Category.MOISTURISER, None),
    ],
)
def test_a_simple_request_is_read(
    message: str, category: Category | None, concern: Concern | None
) -> None:
    assert read_request(message) == SimpleRequest(category, concern)


@pytest.mark.parametrize(
    "price", ["under 2000 taka", "below 2,000 tk", "within BDT 2000", "under ৳2000"]
)
def test_a_highest_price_is_read(price: str) -> None:
    wanted = SimpleRequest(Category.TARGETED, Concern.DARK_MARKS, 2000)
    assert read_request(f"suggest a serum for dark spots {price}") == wanted
