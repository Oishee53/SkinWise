"""Unit tests for the fixed rules of features B to D: no database, no AI, the clock is an input."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.adapters.fake_llm import FakeLlm
from app.domain.ai_checks import (
    InvalidAiAnswer,
    check_compose,
    check_reaction_read,
    check_shortlist,
    clean_ai_text,
)
from app.domain.ingredient_matcher import avoid_hits, tags_for
from app.domain.ingredient_parser import ListTooLong, parse_list
from app.domain.product import Product
from app.domain.product_filters import Constraints, Rejection, price_order, rejection
from app.domain.reaction_rules import strongest_rule
from app.domain.routine_item_rules import (
    CheckinAnswer,
    NextStep,
    PlanStep,
    RoutineStatus,
    can_change,
    checkin_offsets,
    checkin_outcome,
    patch_day,
    patch_test_done,
    step_unlocked,
)
from app.domain.routine_rules import (
    Category,
    RoutineEntry,
    TimeOfDay,
    added_findings,
    breaks_unknown_rule,
    check_routine,
)
from app.domain.safety_outcome import Exclusions, IngredientTag
from app.domain.skin_profile import Concern
from app.domain.url_guard import is_allowed_url
from app.domain.warning_words import keyword_signs
from app.services.ports import LlmUnavailable, ReactionReadRequest

NOW = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
T = IngredientTag


# Ingredient parsing and tags ------------------------------------------------------------


def test_a_full_list_is_split_on_commas_but_not_inside_brackets_or_numbers() -> None:
    parsed = parse_list(
        "Ingredients: Water, 1,2-Hexanediol, Oryza Sativa (Rice, Bran) Extract, A, B"
    )
    assert parsed.readable
    assert parsed.names == (
        "Water",
        "1,2-Hexanediol",
        "Oryza Sativa (Rice, Bran) Extract",
        "A",
        "B",
    )


@pytest.mark.parametrize("text", ["Water, Glycerin, Retinol...", "Water, Retinol, etc.", "Water"])
def test_a_cut_short_or_tiny_list_is_not_readable(text: str) -> None:
    assert parse_list(text).readable is False


def test_a_huge_list_is_refused() -> None:
    with pytest.raises(ListTooLong):
        parse_list("x" * 3001)


@pytest.mark.parametrize(
    ("name", "tag"),
    [
        ("Retinyl Palmitate", T.RETINOID),
        ("GLYCOLIC ACID", T.EXFOLIATING_ACID),
        ("Salix Alba (Willow) Bark Extract", T.SALICYLIC_ACID),
        ("Parfum", T.FRAGRANCE),
        ("Linalool", T.FRAGRANCE),
        ("Sodium Lauryl Sulfate", T.DRYING_CLEANSING_AGENT),
    ],
)
def test_names_on_the_safety_lists_get_their_tag(name: str, tag: IngredientTag) -> None:
    assert tag in tags_for(name)


@pytest.mark.parametrize(
    ("name", "tag"),
    [  # spellings seen on real shop pages on 2026-12-24
        ("Fragrance / Parfum", T.FRAGRANCE),
        ("Perfume/Fragrance", T.FRAGRANCE),
        ("Capryloyl Salicylic Acid", T.SALICYLIC_ACID),
        ("3-0-Ethyl Ascorbic Acid", T.VITAMIN_C),
        ("Micro Particle Zinc Oxide", T.MINERAL_UV_FILTER),
        ("Salicylic Acid (BHA; 2%)", T.SALICYLIC_ACID),
        ("Retinol(500 IU; 0.1%)", T.RETINOID),
        ("Some Seed Oil (5, Retinol, Seed Oil 750mg", T.RETINOID),  # bracket never closed
    ],
)
def test_real_label_spellings_get_their_tag(name: str, tag: IngredientTag) -> None:
    assert tag in tags_for(name)


def test_an_avoided_name_is_found_when_its_bracket_is_messy() -> None:
    assert avoid_hits(("niacinamide",), ("Niacinamide(Vitamin B3; 10%)",))
    assert avoid_hits(("linalool",), ("Seed Oil (5, Linalool, Seed Oil 750mg",))


def test_a_full_stop_or_a_star_between_two_names_splits_them() -> None:
    parsed = parse_list(
        "Water, Glycerin, Pentylene Glycol'. Capryloyl Salicylic Acid, "
        "Aloe Extract *Retinol, C.I. 77491"
    )
    assert "Capryloyl Salicylic Acid" in parsed.names
    assert "Retinol" in parsed.names and "C.I. 77491" in parsed.names


def test_a_list_with_names_run_together_is_not_readable() -> None:
    blob = "Skin Conditioning 5 Prunus Seed Meal Abrasive 6 Parfum Masking 7 Emollient " * 2
    assert not parse_list(f"Water, Glycerin, Betaine, Panthenol, Allantoin, {blob}").readable


def test_citric_acid_is_not_treated_as_an_exfoliating_acid() -> None:
    assert T.EXFOLIATING_ACID not in tags_for("Citric Acid")


def test_the_avoid_list_catches_fragrance_by_tag_and_other_entries_by_name() -> None:
    names = ["Water", "Linalool", "Mystery Oil"]
    assert set(avoid_hits(["fragrance"], names)) == {"Linalool"}
    assert set(avoid_hits(["mystery oil"], names)) == {"Mystery Oil"}
    assert avoid_hits(["coconut"], names) == ()


# Routine rules ---------------------------------------------------------------------------


def entry(
    item_id: str,
    category: Category,
    *tags: IngredientTag,
    time: TimeOfDay = TimeOfDay.EVENING,
    known: bool = True,
) -> RoutineEntry:
    return RoutineEntry(item_id, item_id, category, time, frozenset(tags), known)


def rules_of(entries: list[RoutineEntry]) -> set[str]:
    return {rule for f in check_routine(entries).findings for rule in f.rule_ids}


def test_a_retinoid_with_an_acid_clashes_and_both_need_sunscreen() -> None:
    found = rules_of(
        [
            entry("r", Category.TARGETED, T.RETINOID),
            entry("a", Category.TARGETED, T.EXFOLIATING_ACID),
        ]
    )
    assert {"R-CLASH-01", "R-SUN-01"} <= found


def test_vitamin_c_in_the_morning_and_a_retinoid_at_night_do_not_clash() -> None:
    entries = [
        entry("c", Category.TARGETED, T.VITAMIN_C, time=TimeOfDay.MORNING),
        entry("r", Category.TARGETED, T.RETINOID, time=TimeOfDay.EVENING),
        entry("s", Category.SUNSCREEN, time=TimeOfDay.MORNING),
    ]
    assert "R-CLASH-02" not in rules_of(entries)


def test_a_drying_cleanser_needs_a_moisturiser() -> None:
    cleanser = entry("c", Category.CLEANSER, T.DRYING_CLEANSING_AGENT, time=TimeOfDay.BOTH)
    assert "R-BAL-01" in rules_of([cleanser])
    assert "R-BAL-01" not in rules_of([cleanser, entry("m", Category.MOISTURISER)])
    assert added_findings([], cleanser) == ("R-BAL-01",)


def test_an_existing_break_does_not_count_against_a_new_candidate() -> None:
    kept = [entry("r", Category.TARGETED, T.RETINOID)]  # already needs a sunscreen
    assert added_findings(kept, entry("m", Category.MOISTURISER)) == ()


def test_with_an_unknown_product_kept_no_strong_active_is_added() -> None:
    kept = [entry("u", Category.OTHER, known=False)]
    assert breaks_unknown_rule(kept, entry("r", Category.TARGETED, T.RETINOID))
    assert not breaks_unknown_rule(kept, entry("m", Category.MOISTURISER))


# Product filters -------------------------------------------------------------------------


def product(**changes: object) -> Product:
    values: dict[str, object] = {
        "id": uuid4(),
        "source_url": "sample://x",
        "name": "Cream",
        "brand": "COSRX",
        "category": Category.MOISTURISER,
        "price_bdt": 1000,
        "in_stock": True,
        "ingredients": ("Water", "Glycerin", "Panthenol", "Squalane", "Ceramide NP"),
        "price_fetched_at": NOW,
        "ingredients_fetched_at": NOW,
    }
    values.update(changes)
    return Product(**values)  # type: ignore[arg-type]


def constraints(**changes: object) -> Constraints:
    values: dict[str, object] = {
        "exclusions": Exclusions(),
        "avoid_texts": (),
        "budget_bdt": 1500,
        "excluded_product_ids": frozenset(),
        "reported_product_ids": frozenset(),
        "blocked_names": frozenset(),
        "now": NOW,
    }
    values.update(changes)
    return Constraints(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"brand": "Some Western Brand"}, Rejection.NOT_KOREAN),
        ({"ingredients": None}, Rejection.NO_INGREDIENTS),
        ({"ingredients_fetched_at": NOW - timedelta(days=31)}, Rejection.NO_INGREDIENTS),
        ({"ingredients": ("Water", "Hydroquinone", "A", "B", "C")}, Rejection.HYDROQUINONE),
        ({"in_stock": False}, Rejection.OUT_OF_STOCK),
        ({"price_bdt": None}, Rejection.NO_PRICE),
        ({"price_fetched_at": NOW - timedelta(days=8)}, Rejection.NO_PRICE),
        ({"price_bdt": 1600}, Rejection.OVER_BUDGET),
    ],
)
def test_each_fixed_filter_rejects_with_its_reason(
    changes: dict[str, object], reason: Rejection
) -> None:
    assert rejection(product(**changes), constraints()) is reason


def test_safety_exclusions_and_the_avoid_list_reject() -> None:
    retinol = product(ingredients=("Water", "Retinol", "Glycerin", "Squalane", "Panthenol"))
    excluded = constraints(exclusions=Exclusions(excluded_tags=frozenset({T.RETINOID})))
    assert rejection(retinol, excluded) is Rejection.SAFETY
    assert rejection(product(), constraints(avoid_texts=("squalane",))) is Rejection.AVOID_LIST


@pytest.mark.parametrize(
    "name",
    [
        "Azelaic Acid 20% Cream (AZ20)",
        "Oat In Gentle Exfoliating Face Cleanser",
        "BHA Blackhead Clearing Facial Cleanser",
        "DC Facial Drying Cream Face Sebum Control",
        "Centella Blemish Cream",
        "Kojic Acid Vitamin C Facial Cream",
        "Vita C Dark Spot Care Cream",
        "Anti-Melasma Cica Cream",
        "Bakuchiol Plump Bounce Cream",
        "Tea Tree Acne Foam",
        "Sugar Scrub Wash",
    ],
)
def test_gentle_only_refuses_a_treatment_sold_as_a_basic(name: str) -> None:
    gentle = constraints(exclusions=Exclusions(gentle_only=True))

    assert rejection(product(name=name), gentle) is Rejection.SAFETY
    assert rejection(product(name=name), constraints()) is None


@pytest.mark.parametrize(
    "name",
    [
        "Haruharu Wonder Black Rice Ceramide Barrier Cream",
        "Hyaluronic Acid Aqua Gel Cream",
        "Low pH Cleansing Foam",
        "AtoBarrier 365 Cream",
    ],
)
def test_gentle_only_keeps_a_plain_product(name: str) -> None:
    assert (
        rejection(product(name=name), constraints(exclusions=Exclusions(gentle_only=True))) is None
    )


@pytest.mark.parametrize(
    ("name", "allowed"),
    [
        ("Daily Sun Lotion", False),  # no SPF in the name: we cannot tell
        ("Sun Gel SPF 15", False),
        ("Sun Gel SPF30 PA++++", True),
        ("Sun Cream spf 50+", True),
    ],
)
def test_gentle_only_needs_a_sunscreen_that_says_spf_30_or_more(name: str, allowed: bool) -> None:
    sunscreen = product(name=name, category=Category.SUNSCREEN)
    gentle = constraints(exclusions=Exclusions(gentle_only=True))

    assert rejection(sunscreen, gentle) is (None if allowed else Rejection.SAFETY)
    assert rejection(sunscreen, constraints()) is None


def test_stock_and_budget_are_not_rechecked_at_start_using() -> None:
    assert rejection(product(in_stock=False), constraints(), check_stock_and_budget=False) is None


def test_price_order_puts_the_cheapest_first() -> None:
    cheap, dear = product(price_bdt=500), product(price_bdt=900)
    assert price_order([dear, cheap]) == [cheap, dear]


# Patch test, status changes and check-ins ------------------------------------------------


def test_start_using_is_allowed_after_7_full_days() -> None:
    started = NOW - timedelta(days=6, hours=23)
    assert patch_day(started, NOW) == 7
    assert not patch_test_done(started, NOW)
    assert patch_test_done(NOW - timedelta(days=7), NOW)


def test_a_stopped_item_never_changes_status_again() -> None:
    assert not any(can_change(RoutineStatus.STOPPED, s) for s in RoutineStatus)
    assert can_change(RoutineStatus.PATCH_TESTING, RoutineStatus.IN_USE)
    assert not can_change(RoutineStatus.PLANNED, RoutineStatus.IN_USE)


def test_check_in_dates_follow_the_product_and_goal() -> None:
    assert checkin_offsets(Category.CLEANSER, Concern.BREAKOUTS) == (timedelta(days=10),)
    assert checkin_offsets(Category.TARGETED, Concern.BREAKOUTS) == (
        timedelta(weeks=6),
        timedelta(weeks=12),
    )
    assert checkin_offsets(Category.TARGETED, Concern.DARK_MARKS) == (timedelta(weeks=8),)


def test_acne_not_better_after_8_weeks_goes_to_a_dermatologist() -> None:
    outcome = checkin_outcome(
        CheckinAnswer.NO_CHANGE, Category.TARGETED, Concern.BREAKOUTS, timedelta(weeks=8)
    )
    assert outcome.step is NextStep.SEE_DERMATOLOGIST and outcome.rule_id == "R-DERM-05"
    early = checkin_outcome(
        CheckinAnswer.NO_CHANGE, Category.TARGETED, Concern.BREAKOUTS, timedelta(weeks=6)
    )
    assert early.step is NextStep.KEEP_GOING


def test_irritation_at_a_check_in_opens_the_reaction_report() -> None:
    outcome = checkin_outcome(
        CheckinAnswer.IRRITATION, Category.CLEANSER, Concern.DRYNESS, timedelta(days=10)
    )
    assert outcome.step is NextStep.OPEN_REACTION


def test_a_plan_step_unlocks_after_earlier_first_check_ins_or_stops() -> None:
    steps = [
        PlanStep(1, RoutineStatus.IN_USE, None),
        PlanStep(2, RoutineStatus.PLANNED, None),
    ]
    assert not step_unlocked(steps, 2)
    assert step_unlocked([PlanStep(1, RoutineStatus.IN_USE, CheckinAnswer.NO_CHANGE)], 2)
    assert step_unlocked([PlanStep(1, RoutineStatus.STOPPED, None)], 2)


# Reaction keywords -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "sign"),
    [
        ("my lips are swollen", "face_swelling"),
        ("I can't breathe properly", "breathing"),
        ("there are blisters where I put it", "blistering_rash"),
        ("the rash is spreading fast", "fast_spreading_rash"),
        ("it got in my eye and the eye hurts", "eye_injury"),
    ],
)
def test_a_warning_word_is_found_in_a_typed_message(message: str, sign: str) -> None:
    assert sign in keyword_signs(message)


def test_a_negated_warning_word_still_asks() -> None:
    assert "face_swelling" in keyword_signs("no swelling, just a bit red")


def test_a_mild_message_has_no_warning_sign() -> None:
    assert keyword_signs("a little red and itchy after washing") == ()


def test_an_emergency_sign_wins_over_a_doctor_visit() -> None:
    assert strongest_rule(["fast_spreading_rash", "breathing"]).startswith("R-EMG")


# AI answer checks ------------------------------------------------------------------------


def test_a_shortlist_must_rank_every_input_id_once() -> None:
    picks = check_shortlist(["b", "a"], {"b": ("Good for oily skin", None)}, ["a", "b"])
    assert [p.id for p in picks] == ["b", "a"]
    with pytest.raises(InvalidAiAnswer):
        check_shortlist(["a"], {}, ["a", "b"])
    with pytest.raises(InvalidAiAnswer):
        check_shortlist(["a", "b", "x"], {}, ["a", "b"])


def test_compose_picks_must_come_from_each_categorys_top_3() -> None:
    top = {"CLEANSER": ["c1", "c2", "c3", "c4"]}
    assert check_compose({"CLEANSER": "c2"}, top) == {"CLEANSER": "c2"}
    with pytest.raises(InvalidAiAnswer):
        check_compose({"CLEANSER": "c4"}, top)


def test_ai_text_with_a_link_is_dropped_and_long_text_is_capped() -> None:
    assert clean_ai_text("Buy it at https://example.com now") is None
    cleaned = clean_ai_text("x" * 400)
    assert cleaned is not None and len(cleaned) == 300


def test_a_reaction_read_with_values_outside_the_sets_is_invalid() -> None:
    with pytest.raises(InvalidAiAnswer):
        check_reaction_read("other-id", [], [], None, None, None, False, ["my-id"])
    with pytest.raises(InvalidAiAnswer):
        check_reaction_read(None, ["melting"], [], None, None, None, False, [])
    with pytest.raises(InvalidAiAnswer):
        check_reaction_read(None, [], ["made_up_sign"], None, None, None, False, [])


# Fake AI and address guard ---------------------------------------------------------------


def test_the_fake_ai_reads_symptoms_and_can_be_switched_off() -> None:
    llm = FakeLlm()
    answer = llm.read_reaction(
        ReactionReadRequest("the barrier cream made me red and itchy", (("i1", "Barrier Cream"),))
    )
    assert answer.item_id == "i1"
    assert set(answer.symptoms) == {"redness", "itching"}
    FakeLlm.set_down(True)
    try:
        with pytest.raises(LlmUnavailable):
            llm.read_reaction(ReactionReadRequest("red", ()))
    finally:
        FakeLlm.set_down(False)


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://www.skinnora.com/product/x/", True),
        ("http://www.skinnora.com/product/x/", False),
        ("https://skinnora.com.evil.example/", False),
        ("https://user:pw@skinnora.com/", False),
        ("https://www.skinnora.com/shop/?filter=1", False),
        ("https://www.skinnora.com:8443/", False),
    ],
)
def test_only_plain_https_skinnora_addresses_are_fetched(url: str, allowed: bool) -> None:
    assert is_allowed_url(url) is allowed
