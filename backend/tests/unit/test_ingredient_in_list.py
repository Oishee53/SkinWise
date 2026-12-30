"""Is this ingredient in the product? Read by code from the whole list (feature 32)."""

import pytest

from app.domain.ingredient_answer import LIST_START, in_list_text, unchecked_ingredient

LIST = ("Water", "Niacinamide", "Ceramide NP", "Sodium Hyaluronate", "Cetyl Alcohol")


def says(typed: str, *names: str) -> str:
    text = in_list_text("X Cream", names or LIST, typed)
    assert text.startswith(f"{LIST_START}X Cream:")
    return text


@pytest.mark.parametrize("names", [None, ()])
def test_without_a_full_list_it_never_says_no(names: tuple[str, ...] | None) -> None:
    text = in_list_text("X Cream", names, "retinol")
    assert "cannot say" in text and "No: " not in text


def test_a_word_we_do_not_know_is_not_a_plain_no() -> None:
    text = says("retinoll")
    assert "No: " not in text and "spelling" in text


@pytest.mark.parametrize(
    "relative", ["Retinal", "Retinyl Palmitate", "Hydroxypinacolone Retinoate"]
)
def test_a_relative_is_not_hidden_behind_a_no(relative: str) -> None:
    text = says("retinol", "Water", relative)
    assert "No: " not in text and relative in text


@pytest.mark.parametrize(
    ("typed", "names", "found"),
    [
        ("vitamin c", ("Water", "Ascorbyl Glucoside"), "Ascorbyl Glucoside"),
        ("fragrance", ("Water", "Parfum"), "Parfum"),
        ("AHA", ("Water", "Lactic Acid"), "Lactic Acid"),
        ("parabens", ("Water", "Methylparaben"), "Methylparaben"),
        ("water", ("Aqua", "Glycerin"), "Aqua"),
    ],
)
def test_other_names_are_found(typed: str, names: tuple[str, ...], found: str) -> None:
    text = says(typed, *names)
    assert "No: " not in text and found in text


@pytest.mark.parametrize(
    ("typed", "found"), [("niacinamide", "Niacinamide"), ("Ceramides", "Ceramide NP")]
)
def test_yes_names_what_is_on_the_label(typed: str, found: str) -> None:
    assert f"Yes: its list has {found}." in says(typed)


def test_no_says_how_many_were_read_and_that_the_pack_decides() -> None:
    text = says("retinol")
    assert "No: retinol is not one of the 5 ingredients" in text and "pack" in text


def test_part_of_a_word_is_not_a_match() -> None:
    assert "Yes: " not in says("urea", "Water", "Diazolidinyl Ureaform")


# What the AI writes about an ingredient is compared with the whole list

SUN = (("Water", "Niacinamide", "Retinal", "Hyaluronic Acid"),)
TWO = (("Water", "Glycerin"), ("Water", "Niacinamide"))


@pytest.mark.parametrize(
    ("sentence", "lists", "wrong"),
    [
        ("No, the X Gel does not contain retinol.", SUN, "retinol"),  # it has a relative
        ("It doesn\u2019t have any niacinamide.", SUN, "niacinamide"),
        ("It is light and without niacinamide.", SUN, "niacinamide"),
        ("It is niacinamide-free.", SUN, "niacinamide"),
        ("Niacinamide is not listed.", SUN, "niacinamide"),
        ("It contains hyaluronic acid but no niacinamide.", SUN, "niacinamide"),
        ("It contains niacinamide and vitamin C.", SUN, "vitamin c"),
        ("None of these contain niacinamide.", TWO, "niacinamide"),
        ("We have no information about retinol in that sunscreen.", SUN, "retinol"),
        ("It does not contain retinol.", (None,), "retinol"),
        ("Yes, it contains retinol.", (None,), "retinol"),
    ],
)
def test_a_wrong_or_unchecked_word_about_the_list_is_found(
    sentence: str, lists: tuple[tuple[str, ...] | None, ...], wrong: str
) -> None:
    assert unchecked_ingredient(sentence, lists) == wrong


@pytest.mark.parametrize(
    "sentence",
    [
        "No, the X Hyaluronic Acid Gel does not contain vitamin C.",
        "It contains niacinamide and hyaluronic acid.",
        "The No.1 Niacinamide Gel costs 900 taka.",
        "It has no buyer reviews.",
        "It contains niacinamide, which goes well with your vitamin C serum.",
        "Niacinamide may help with dark marks.",
        "We have no information about its smell.",
    ],
)
def test_what_the_list_confirms_is_fine(sentence: str) -> None:
    assert unchecked_ingredient(sentence, SUN) is None


def test_one_of_two_products_may_have_it() -> None:
    assert unchecked_ingredient("One contains niacinamide.", TWO) is None
