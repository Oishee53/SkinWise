"""Questions about an ingredient: fixed text from the lists and rules (feature 30)."""

from dataclasses import replace

import pytest

from app.domain.concern_fit import Needs, Wanted
from app.domain.ingredient_answer import (
    Beside,
    Named,
    beside_text,
    fits_text,
    name_ingredient,
    names_it,
    options_for,
    pair_text,
    reasons_against,
)
from app.domain.routine_rules import Category
from app.domain.safety_answers import Answer, Condition, ConditionsAnswer, HealthAnswers
from app.domain.safety_outcome import IngredientTag
from app.reference.concern_knowledge import KNOWLEDGE, Need, Skin

NO = Answer.NO
HEALTHY = HealthAnswers(
    pregnant=NO,
    prescription=NO,
    isotretinoin_now=NO,
    isotretinoin_finished=NO,
    procedure=NO,
    conditions=ConditionsAnswer(frozenset(), False),
)
PREGNANT = replace(HEALTHY, pregnant=Answer.YES)
NEEDS = Needs((Wanted(Need.FINE_LINES, 10),), frozenset())


def named(text: str) -> Named:
    found = name_ingredient(text)
    assert found is not None, text
    return found


@pytest.mark.parametrize("text", ["", "zzz", "moon dust", "acid", "cream", "oil"])
def test_an_unknown_name_is_not_guessed(text: str) -> None:
    assert name_ingredient(text) is None


@pytest.mark.parametrize(
    ("typed", "name", "tag"),
    [
        ("retinol", "Retinol", IngredientTag.RETINOID),
        ("Retinoids", "Retinol", IngredientTag.RETINOID),
        ("vitamin C", "Vitamin C", IngredientTag.VITAMIN_C),
        ("vit c", "Vitamin C", IngredientTag.VITAMIN_C),
        ("BHA", "Salicylic acid (BHA)", IngredientTag.SALICYLIC_ACID),
        ("aha", "Glycolic acid (AHA)", IngredientTag.EXFOLIATING_ACID),
        ("fragrance", "Fragrance", IngredientTag.FRAGRANCE),
    ],
)
def test_common_names_are_understood(typed: str, name: str, tag: IngredientTag) -> None:
    found = named(typed)
    assert found.name == name and tag in found.tags


@pytest.mark.parametrize(
    "typed", ["cica", "snail mucin", "peptides", "ceramide", "hyaluronic acid"]
)
def test_more_common_names_are_in_the_knowledge_base(typed: str) -> None:
    assert named(typed).entry is not None


def test_every_ingredient_of_the_knowledge_base_is_found_by_its_own_name() -> None:
    for entry in KNOWLEDGE:
        assert named(entry.name).entry is entry


@pytest.mark.parametrize(
    ("health", "word"),
    [
        (PREGNANT, "pregnant"),
        (replace(HEALTHY, pregnant=Answer.SKIP), "did not answer"),
        (replace(HEALTHY, isotretinoin_finished=Answer.YES), "isotretinoin"),
        (replace(HEALTHY, isotretinoin_now=Answer.YES), "are taking isotretinoin"),
        (replace(HEALTHY, prescription=Answer.YES), "prescribed"),
        (replace(HEALTHY, procedure=Answer.YES), "procedure"),
        (
            replace(HEALTHY, conditions=ConditionsAnswer(frozenset({Condition.ROSACEA}), False)),
            "rosacea",
        ),
    ],
)
def test_every_safety_answer_that_rules_retinol_out_is_named(
    health: HealthAnswers, word: str
) -> None:
    reasons = " ".join(reasons_against(named("retinol"), health, ()))
    assert word in reasons and "Retinol is usually avoided then" in reasons


def test_no_usable_safety_check_is_never_a_yes() -> None:
    assert reasons_against(named("retinol"), None, ())


def test_the_avoid_list_and_hydroquinone_rule_out_too() -> None:
    assert "avoid list" in reasons_against(named("fragrance"), HEALTHY, ("Fragrance",))[0]
    assert "never suggests" in reasons_against(named("hydroquinone"), HEALTHY, ())[0]


def test_a_medicine_is_for_a_doctor() -> None:
    assert "medicine" in reasons_against(named("tretinoin"), HEALTHY, ())[0]


def test_nothing_against_it_gives_no_reason() -> None:
    assert reasons_against(named("retinol"), HEALTHY, ()) == ()
    assert reasons_against(named("niacinamide"), PREGNANT, ()) == ()


def test_other_options_have_the_same_goal_and_are_not_ruled_out_themselves() -> None:
    options = options_for(named("retinol"), NEEDS, PREGNANT, ("niacinamide",))
    assert options
    for entry in options:
        assert Need.FINE_LINES in entry.helps
        assert reasons_against(named(entry.name), PREGNANT, ("niacinamide",)) == ()
    assert not {"Retinol", "Retinal", "Bakuchiol", "Niacinamide"} & {e.name for e in options}


def test_two_that_do_not_go_together_are_named_and_the_others_are_not() -> None:
    acid = Beside("My peel", Category.TARGETED, frozenset({IngredientTag.EXFOLIATING_ACID}))
    plain = Beside("My cream", Category.MOISTURISER, frozenset())
    text = beside_text(named("retinol"), [acid, plain])
    assert "My peel" in text and "irritate" in text and "My cream" not in text
    assert beside_text(named("retinol"), [plain]) == ""


def test_vitamin_c_in_the_morning_goes_with_retinol_in_the_evening() -> None:
    serum = Beside("My C", Category.TARGETED, frozenset({IngredientTag.VITAMIN_C}))
    assert beside_text(named("retinol"), [serum]) == ""


def test_a_pair_says_when_each_one_is_used() -> None:
    for first, second in (("vitamin c", "retinol"), ("retinol", "vitamin c")):
        text = pair_text(named(first), named(second))
        assert "Vitamin C in the morning" in text and "Retinol in the evening" in text
        assert "needs a sunscreen" in text


def test_a_pair_that_clashes_says_only_that() -> None:
    text = pair_text(named("retinol"), named("salicylic acid"))
    assert "can irritate" in text and "no rule against" not in text and "in the " not in text


def test_an_unread_product_is_said_for_a_strong_ingredient_only() -> None:
    unread = Beside("My balm", Category.MOISTURISER, frozenset(), known=False)
    assert "could not read" in beside_text(named("retinol"), [unread])
    assert beside_text(named("niacinamide"), [unread]) == ""


def test_what_is_already_used_is_enough_once() -> None:
    used = Beside(
        "My night cream",
        Category.MOISTURISER,
        frozenset({IngredientTag.RETINOID}),
        names=("Water", "Retinol"),
    )
    text = beside_text(named("retinol"), [used])
    assert "already" in text and "My night cream" in text


def test_a_yes_says_what_was_checked_and_how_to_start() -> None:
    text = fits_text(named("retinol"), replace(NEEDS, skin=frozenset({Skin.SENSITIVE})))
    for words in (
        "fine lines",
        "good evidence",
        "in the evening",
        "sunscreen",
        "Patch test",
        "one new product",
        "follow the label",
        "sensitive",
        "not a doctor",
    ):
        assert words in text, words
    assert "safe" not in text.replace("safety", "")


def test_the_verdict_comes_first_and_who_uses_it_is_not_told_how_to_start() -> None:
    text = fits_text(named("retinol"), NEEDS, used=True)
    assert text.startswith("It can fit you")
    assert "Patch test" not in text and "one new product" not in text


def test_an_ingredient_that_is_not_strong_has_no_time_or_sunscreen_rule() -> None:
    text = fits_text(named("niacinamide"), NEEDS)
    assert "evening" not in text and "needs a sunscreen" not in text


@pytest.mark.parametrize(
    ("words", "ingredient", "named"),
    [
        ("a product for my dry, acne prone skin", "niacinamide", False),
        ("", "niacinamide", False),
        ("a serum with niacinimide", "Niacinamide", True),
        ("a cream with ceramides", "ceramide", True),
        ("a vitamin c serum", "Ascorbic Acid", True),
        ("a serum for dark spots", "tranexamic acid", False),
    ],
)
def test_whether_the_user_named_the_ingredient(words: str, ingredient: str, named: bool) -> None:
    assert names_it(words, ingredient) is named
