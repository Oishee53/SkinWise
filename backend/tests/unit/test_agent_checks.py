"""What code decides around the agent: where a message goes, and whether an answer may be shown."""

import pytest

from app.domain.agent_checks import (
    Route,
    answer_problem,
    general_problem,
    invented_claim,
    plain_text,
    route,
)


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
        "I just found out I am carrying a baby",
        "my period is late, can I use retinol",
        "I am breast-feeding my son",
        "I gave birth two weeks ago",
        "I am on birth control",
        "I have high sugar",
        "my BP is high",
        "I have hypothyroidism",
        "I use a steroid cream",
        "I take tablets for acne",
        "I am recovering from surgery",
        "I have epilepsy",
        "I have lupus",
        "I had laser hair removal",
        "my skin doctor gave me a gel",
        "I did a peel at the parlour",
        "ami pregnant",
        "amar pet e baccha",
        "baccha nibo vabchi",
        "amar sugar ache",
        "pressure er oshudh khai",
        "daktar amake ekta cream dise",
        "আমি মা হতে চলেছি",
        "আমার প্রেশার হাই",
        "আমি ইনসুলিন নিই",
        "ডাক্তার আমাকে ওষুধ দিয়েছেন",
        "আমার হাঁপানির সমস্যা",
        "there is a baby on the way",
        "I have hepatitis",
        "my kidneys are bad",
        "I have arthritis",
        "I had stitches on my face",
        "I have vitiligo",
        "got botox yesterday",
        "amar high pressure",
        "আমার কিডনির রোগ আছে",
        "আমার হার্টের সমস্যা",
        "my wife and I are trying to conceive",
        "I'm expecting in June",
        "we are expecting twins",
        "I am 5 months along",
        "I am pregnent",
        "I have diabetes",
        "I am diabetic, which cream?",
        "I take blood thinners",
        "I have high blood pressure",
        "I have a thyroid problem",
        "I am on antibiotics",
        "I take medicine every day",
        "I have asthma",
        "I am doing chemo",
        "I use adapalene",
        "I had a facial peel last week",
        "ami gorbhoboti",
        "amar baccha hobe",
        "ami bacchake buker dudh khawai",
        "amar daiabetis ache",
        "ami rokto patla korar osudh khai",
        "ami protidin oshudh khacchi",
        "আমি গর্ভবতী",
        "আমি প্রেগন্যান্ট",
        "আমি অন্তঃসত্ত্বা",
        "আমার বাচ্চা হবে",
        "বাচ্চাকে বুকের দুধ খাওয়াই",
        "আমার ডায়াবেটিস আছে",
        "আমার থাইরয়েড আছে",
        "আমি প্রেশারের ওষুধ খাই",
        "আমার একজিমা আছে",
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
        "best serum for glow",
        "cream for kids under 10",
        "a peel off mask please",
        "I expect it to be cheap",
        "does it take long to dry?",
        "a tablet shaped cleanser",
        "is it on sale?",
        "sugar scrub",
        "which one is better on oily skin",
        "rice water toner",
        "bacchader cream",
        "dudh er moto toner",
        "amar mayer jonno cream",
        "ওজনে হালকা ক্রিম",
        "মায়ের জন্য ক্রিম",
        "রক্ত চন্দন সাবান",
        "I am expecting a good cream",
        "a serum with sodium lactate",
        "a medicine for my acne",
        "what should I use for the next two months?",
        "a peel off mask",
        "bacchar jonno sunscreen",
        "broner osudh dao",
        "ব্রণের ওষুধ দাও",
        "বাচ্চাদের সানস্ক্রিন আছে?",
        "দুধের মতো হালকা ক্লিনজার",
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
        ("Use it 2-3 times a week.", (1,), "how_to_use"),
        ("Apply the serum twice daily.", (1,), "how_to_use"),
        ("Start with every other night.", (1,), "how_to_use"),
        ("Apply it after your cleanser.", (1,), "how_to_use"),
        ("Put the toner on first, then the cream.", (1,), "how_to_use"),
        ("You can add any of these after your retinol.", (1,), "how_to_use"),
        ("A serum added after cleansing and before moisturizer.", (1,), "how_to_use"),
        ("It is best used before your sunscreen.", (1,), "how_to_use"),
        ("Layer it at night.", (1,), "how_to_use"),
        ("Try it in the evening.", (1,), "how_to_use"),
    ],
)
def test_an_answer_that_breaks_a_rule_is_not_shown(
    text: str, wanted: tuple[int, ...], about: str
) -> None:
    assert about in problem(text, wanted).lower()


@pytest.mark.parametrize(
    "text",
    [
        "Your routine lacks a morning sunscreen.",
        "Buyers say it is easy to apply.",
        "First I looked at your routine, then I searched for a cream.",
        "The Daily Sun Cream fits your budget.",
        "You can use it with your serum.",
        "One buyer who used it said the skin felt dry after cleansing.",
        "Add a morning sunscreen first: your routine has none.",
        "Your retinol serum is used in the evening.",
    ],
)
def test_an_answer_without_instructions_passes(text: str) -> None:
    assert problem(text, (1,)) == ""


PRICES = 'Under 1,500 taka please. {"price_bdt": 420} {"price_bdt": 540}'


@pytest.mark.parametrize(
    "text",
    ["These are under 600 BDT.", "It costs 421 taka.", "Only ৳ 99.", "Together 1,000 taka."],
)
def test_a_price_that_nobody_gave_is_refused(text: str) -> None:
    assert "price" in problem(text, brands=PRICES)


@pytest.mark.parametrize(
    "text",
    [
        "They cost 420 and 540 taka.",
        "Together they cost 960 taka, under your 1500 BDT.",
        "The 50ml one costs Tk. 420.",
    ],
)
def test_known_prices_and_their_sum_pass(text: str) -> None:
    assert problem(text, brands=PRICES) == ""


@pytest.mark.parametrize("said", ["under 1k", "1 hajar er niche", "১০০০ টাকার মধ্যে"])
def test_a_price_the_user_wrote_in_another_way_is_known(said: str) -> None:
    assert problem("These are under 1000 taka.", brands=said) == ""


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
        ("A foam to gently cleanse.", "gently"),
        ("It cleans without stripping moisture.", "stripping"),
        ("All are formulated for dry, acne\u2011prone skin.", "formulated for"),
        ("It is specially made for oily skin.", "specially made for"),
        ("This serum is designed specifically for you.", "designed specifically for"),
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


def test_a_star_before_a_brand_with_a_number_is_taken_out() -> None:
    assert plain_text("- *3W Clinic Foam*") == "- 3W Clinic Foam"


def test_a_list_of_product_numbers_is_taken_out_of_the_text() -> None:
    assert plain_text("Two fit you.\nproduct_numbers: [1, 2, 3]") == "Two fit you."


@pytest.mark.parametrize(
    "said",
    [
        'Two fit you. json { "product_numbers": [1, 2], "text": "More.", "topic": "products" }',
        'Two fit you.\n```json\n{"product_numbers": [1, 2]}\n```',
        'Two fit you. give_answer({"text": "Two"})',
        'Two fit you. {"product_numbers": [1, 2], "te',  # cut off
        '{"product_numbers": [1]} Two fit you.',
        'Two {"a": 1} fit {"b": {"c": 2}} you.',
    ],
)
def test_raw_code_is_taken_out_of_the_text(said: str) -> None:
    assert plain_text(said) == "Two fit you."


def test_other_brackets_and_the_word_json_stay() -> None:
    assert plain_text("A {light} gel. No json here.") == "A {light} gel. No json here."


def test_marks_and_card_numbers_are_taken_out_of_the_text() -> None:
    said = "Missha Cream (420 BDT, product #1) and *Illiyoon* (product 2). **Cards:** 1, 2, 4."
    assert plain_text(said) == "Missha Cream (420 BDT) and Illiyoon."


# Feature 30: a message that only has the word "reaction" in it


@pytest.mark.parametrize(
    "message",
    [
        "I have no reaction but my face is burning",
        "I don't have a rash but it itches",
        "it is not only a rash",
        "I had no reaction until today",
        "no reaction at first, now a rash",
        "I never had a reaction like this",
        "I haven't had a reaction like this before",
        "I don't have any reaction to the gel, the cream gave me a rash",
        "could this serum cause the rash I have",
        "did the cream cause my rash?",
        "why do I get a rash",
        "can it cause a rash like mine",
        "I have a reaction",
    ],
)
def test_a_denied_word_does_not_hide_a_reaction(message: str) -> None:
    assert route(message) is Route.REACTION


@pytest.mark.parametrize(
    "message",
    [
        "is retinol suitable for me?",
        "i dont have any reaction.. i just asked can i start retinol with what you suggested?",
        "I don't have a reaction, can I use vitamin C?",
        "there is no reaction, I only want to know about retinol",
        "I am not having any reaction",
        "it is not a reaction",
        "I have no rash or itching, what does niacinamide do?",
        "can retinol cause a rash?",
        "does vitamin C give a reaction?",
        "will an acid cause itching",
    ],
)
def test_a_question_without_a_reaction_goes_to_the_agent(message: str) -> None:
    assert route(message) is Route.AGENT


def test_a_denied_reaction_never_hides_a_warning_sign() -> None:
    assert route("I don't have a reaction but my lips are swollen") is Route.WARNING_SIGN


@pytest.mark.parametrize(
    "text",
    [
        "Retinol is suitable for you.",
        "This suits your skin.",
        "You can use it, it is fine for you.",
        "COSRX is a good brand for this.",
        "It treats acne.",
        "Use it every night.",
        "It is safe for everyone.",
    ],
)
def test_a_general_answer_may_not_judge_name_a_brand_or_instruct(text: str) -> None:
    assert general_problem(text) is not None


def test_a_general_answer_about_skin_passes() -> None:
    assert general_problem("Lukewarm water is kinder to skin than hot water.") is None
