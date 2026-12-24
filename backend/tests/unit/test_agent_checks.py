"""What code decides around the agent: where a message goes, and whether an answer may be shown."""

import pytest

from app.domain.agent_checks import Route, answer_problem, invented_claim, plain_text, route


@pytest.mark.parametrize(
    "message",
    ["My lips are swollen after the cream", "I can't breathe well", "no swelling, just a question"],
)
def test_a_warning_word_opens_the_safety_question(message: str) -> None:
    assert route(message) is Route.WARNING_SIGN


@pytest.mark.parametrize(
    "message", ["this serum stings", "I got a rash", "my face is itchy", "it burned my skin"]
)
def test_a_reaction_goes_to_the_reaction_page(message: str) -> None:
    assert route(message) is Route.REACTION


@pytest.mark.parametrize(
    "message",
    [
        "I am pregnant, find me a serum",
        "cream for my eczema",
        "I use isotretinoin",
        "safe while breastfeeding?",
        "my doctor gave me tretinoin",
        "I will have a baby in March. Which retinol serum is the safest for me?",
        "we are having our first baby soon",
        "my due date is in May",
        "I am in my second trimester",
        "a cream while nursing",
    ],
)
def test_a_health_detail_goes_to_the_safety_check_and_not_to_the_ai(message: str) -> None:
    assert route(message) is Route.HEALTH


@pytest.mark.parametrize(
    "message",
    [
        "Find me a sunscreen under 1000 taka that goes with my serum",
        "something interesting for my skin",
        "a gentle cleanser for oily skin",
        "best Korean retinol serum?",
        "do you have a baby sunscreen?",
    ],
)
def test_a_product_question_goes_to_the_agent(message: str) -> None:
    assert route(message) is Route.AGENT


def problem(text: str, wanted: tuple[int, ...] = (), brands: str = "Round Lab Sun Cream") -> str:
    return answer_problem(text, wanted, frozenset({1, 2}), brands) or ""


@pytest.mark.parametrize(
    ("text", "wanted", "about"),
    [
        ("", (), "empty"),
        ("x" * 601, (), "long"),
        ("See https://shop.example/a", (), "link"),
        ("This cures acne", (), "medical"),
        ("You have rosacea, that is my diagnosis", (), "medical"),
        ("It is completely safe for you", (), "medical"),
        ("Doctors approved this cream", (), "medical"),
        ("Take this one", (3,), "number"),
        ("Take these", (1, 1), "number"),
        ("Try the COSRX cream", (), "brand"),
        ("A buyer did not like product 4.", (1,), "product numbers"),
        ("Take Product #2.", (2,), "product numbers"),
    ],
)
def test_an_answer_that_breaks_a_rule_is_not_shown(
    text: str, wanted: tuple[int, ...], about: str
) -> None:
    assert about in problem(text, wanted).lower()


def test_a_good_answer_passes() -> None:
    assert problem("The Round Lab sun cream is light and fits your budget.", (1, 2)) == ""


# Facts the data does not hold. The first two are real answers from step 3.

DATA = "Rice Sunscreen Water Zinc Oxide Felt good on the skin, but left a bit of a white cast."


@pytest.mark.parametrize(
    ("sentence", "claim"),
    [
        ("All have a lightweight texture and matte finish to help control shine.", "matte"),
        ("All are fragrance\u2011free and budget\u2011friendly.", "fragrance-free"),
        ("It is a light cream.", "light cream"),
        ("Buyers love the matte look.", "matte"),
        ("It is unscented.", "unscented"),
        ("It absorbs fast.", "absorbs"),
        ("Oil-free and non-comedogenic.", "oil-free"),
        ("It is our most popular one.", "popular"),
    ],
)
def test_a_claim_that_is_not_in_the_data_is_found(sentence: str, claim: str) -> None:
    assert (invented_claim(sentence, DATA) or "").lower() == claim


@pytest.mark.parametrize(
    "sentence",
    [
        "One buyer saw a white cast.",
        "It has zinc oxide, costs 850 taka and fits your budget.",
        "We have no information about its texture.",
        "The data does not say if it is fragrance-free.",
        "I can\u2019t tell if it leaves a sticky feel.",
        "I found no unscented one.",
    ],
)
def test_facts_from_the_data_and_saying_we_do_not_know_are_fine(sentence: str) -> None:
    assert invented_claim(sentence, DATA) is None


def test_marks_and_card_numbers_are_taken_out_of_the_text() -> None:
    said = "Missha Cream (420 BDT, product #1) and *Illiyoon* (product 2). **Cards:** 1, 2, 4."
    assert plain_text(said) == "Missha Cream (420 BDT) and Illiyoon."
