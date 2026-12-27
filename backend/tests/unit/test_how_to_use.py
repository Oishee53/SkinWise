"""How to use a product: fixed text from our own rules. What the rules do not say is said."""

from app.domain.how_to_use import GENERAL, HOW_TO_START, NO_RULE, InUse, how_to_text
from app.domain.routine_rules import Category
from app.domain.safety_outcome import IngredientTag as T


def used(name: str = "Serum", *tags: T, category: Category = Category.TARGETED, **more: bool):  # type: ignore[no-untyped-def]
    return InUse(name, category, frozenset(tags), **more)


def test_a_product_the_safety_answers_warn_about_gets_no_instructions() -> None:
    text = how_to_text([used("Retinol", T.RETINOID, ask_doctor=True)], ())
    assert "Retinol: ask your doctor or pharmacist whether this suits you." in text
    assert "evening" not in text and "sunscreen" not in text
    assert "label" not in text  # nothing that sounds like "go ahead"


def test_a_product_without_a_readable_list_gets_no_time_of_day() -> None:
    text = how_to_text([used("Mystery cream", known=False)], ())
    assert "Mystery cream: we could not read its ingredients, so follow its label." in text
    assert "morning" not in text


def test_a_product_in_its_patch_test_is_not_for_the_face_yet() -> None:
    text = how_to_text([used("New serum", patch_testing=True)], ())
    assert "New serum: only on the test spot until the patch test is done" in text


def test_the_time_of_day_comes_from_our_rules() -> None:
    items = [
        used("Retinol", T.RETINOID),
        used("Vitamin C", T.VITAMIN_C),
        used("Sun cream", category=Category.SUNSCREEN),
        used("Face wash", category=Category.CLEANSER),
    ]
    text = how_to_text(items, ())
    assert "Retinol: in the evening." in text
    assert "Vitamin C: in the morning." in text
    assert "Sun cream: in the morning." in text
    assert "Face wash: in the morning and in the evening." in text
    assert "A retinoid or an acid needs a sunscreen in the morning." in text


def test_problems_between_products_are_told_once() -> None:
    clash = "A retinoid or an acid needs a sunscreen in the morning."
    assert how_to_text([used("Retinol", T.RETINOID)], (clash,)).count(clash) == 1


def test_it_says_that_there_is_no_rule_for_how_often_or_the_order() -> None:
    for items in ([used()], []):
        text = how_to_text(items, ())
        assert text.startswith(HOW_TO_START) and text.endswith(NO_RULE)
        assert "how often" in text and "label" in text


def test_a_product_not_in_use_yet_starts_with_a_patch_test() -> None:
    assert "Patch test" in how_to_text([used("Serum", new=True)], ())
    assert "Patch test" not in how_to_text([used("Serum")], ())


def test_without_products_it_tells_the_general_rules() -> None:
    assert GENERAL in how_to_text([], ())
