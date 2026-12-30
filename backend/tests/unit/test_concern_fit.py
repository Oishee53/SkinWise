"""The knowledge base and the score that orders products by what they do for the user."""

import re
from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.concern_fit import Fit, by_fit, fit_of, needs_of, used_twice
from app.domain.product import Product
from app.domain.routine_rules import Category
from app.domain.skin_profile import Concern, Profile, SkinType, Tri, Weather
from app.reference.concern_knowledge import KNOWLEDGE, LESS_SUITED, Evidence, Need

NOW = datetime(2026, 12, 27, tzinfo=UTC)
BASE = ("Water", "Glycerin", "Butylene Glycol")
PROFILE = Profile(
    SkinType.NORMAL,
    Tri.NO,
    Tri.NO,
    Tri.NO,
    Concern.DARK_MARKS,
    (),
    Weather.HOT_HUMID,
    None,
    (),
    5000,
)


def product(
    *names: str, title: str = "Serum", category: Category = Category.TARGETED, price: int = 1000
) -> Product:
    return Product(uuid4(), "", title, "COSRX", category, price, True, (*BASE, *names), NOW, NOW)


def fit(item: Product, profile: Profile = PROFILE) -> Fit:
    return fit_of(item, needs_of(profile))


def helped(item: Product, profile: Profile = PROFILE) -> set[tuple[str, str]]:
    return {(match.need, match.ingredient) for match in fit(item, profile).matches}


# The knowledge base


def test_every_entry_has_a_source_and_helps_with_something() -> None:
    assert len({entry.name for entry in KNOWLEDGE}) == len(KNOWLEDGE)
    for entry in KNOWLEDGE:
        assert entry.helps and entry.source.startswith("https://"), entry.name
        assert set(entry.other_sources) <= set(entry.helps), entry.name
    assert all(item.source.startswith("https://") and item.note for item in LESS_SUITED)


def test_every_concern_has_an_ingredient_with_more_than_early_evidence() -> None:
    for concern in Concern:
        best = max(entry.helps.get(Need(concern.value), 0) for entry in KNOWLEDGE)
        assert best > Evidence.EARLY, concern


def test_no_note_claims_a_cure() -> None:
    for item in LESS_SUITED:
        assert not re.search(r"\b(cure|treat|heal|safe)", item.note)


@pytest.mark.parametrize(
    ("name", "ingredient"),
    [
        ("Niacinamide (5%)", "Niacinamide"),
        ("Alpha-Arbutin", "Arbutin"),
        ("3-O-Ethyl Ascorbic Acid", "Vitamin C derivative"),
        ("Tranexamic acid", "Tranexamic acid"),
        ("Azelaic Acid", "Azelaic acid"),
    ],
)
def test_label_names_are_recognised(name: str, ingredient: str) -> None:
    assert ("dark_marks", ingredient) in helped(product(name))


@pytest.mark.parametrize(
    "name", ["Butyloctyl Salicylate", "Ascorbyl Palmitate", "Retinyl Something", "Cetyl Alcohol"]
)
def test_look_alike_names_are_not_counted(name: str) -> None:
    acne = replace(PROFILE, top_goal=Concern.BREAKOUTS)
    lines = replace(PROFILE, top_goal=Concern.FINE_LINES)
    assert not helped(product(name)) and not helped(product(name), acne)
    assert not helped(product(name), lines)


# Without data, nothing is claimed


def test_a_product_without_a_list_or_without_a_known_ingredient_claims_nothing() -> None:
    assert fit(replace(product(), ingredients=None)).matches == ()
    assert fit(product("Cetyl Alcohol")).matches == ()


# The score


def test_better_evidence_wins_over_price() -> None:
    good = product("Niacinamide", price=3000)
    early = product("Glycyrrhiza Glabra (Licorice) Root Extract", price=500)
    nothing = product(price=100)
    assert by_fit([nothing, early, good], needs_of(PROFILE)) == [good, early, nothing]


def test_price_decides_between_equal_products() -> None:
    dear, cheap = product("Niacinamide", price=2000), product("Niacinamide", price=900)
    assert by_fit([dear, cheap], needs_of(PROFILE)) == [cheap, dear]


def test_the_same_products_come_in_another_order_for_another_concern() -> None:
    spots, dark = product("Salicylic Acid"), product("Tranexamic Acid")
    assert by_fit([spots, dark], needs_of(PROFILE))[0] is dark
    acne = replace(PROFILE, top_goal=Concern.BREAKOUTS)
    assert by_fit([dark, spots], needs_of(acne))[0] is spots


def test_the_top_goal_counts_more_than_all_other_concerns_together() -> None:
    profile = replace(
        PROFILE,
        skin_type=SkinType.OILY,
        acne_prone=Tri.YES,
        other_concerns=(Concern.BREAKOUTS, Concern.OILINESS),
    )
    top, others = product("Azelaic Acid"), product("Benzoyl Peroxide", "Epigallocatechin Gallate")
    assert by_fit([others, top], needs_of(profile))[0] is top


def test_a_concern_named_in_the_chat_goes_first_and_the_profile_goal_still_counts() -> None:
    needs = needs_of(PROFILE, (Concern.FINE_LINES,)).wanted
    assert [need.need for need in needs][:2] == [Need.FINE_LINES, Need.DARK_MARKS]
    assert needs[0].weight > needs[1].weight


def test_two_named_concerns_count_the_same_and_both_beat_the_profile() -> None:
    needs = needs_of(PROFILE, (Concern.BREAKOUTS, Concern.DRYNESS))
    assert [w.need for w in needs.wanted[:3]] == [Need.BREAKOUTS, Need.DRYNESS, Need.DARK_MARKS]
    assert needs.wanted[0].weight == needs.wanted[1].weight > needs.wanted[2].weight
    assert needs.top == (Need.BREAKOUTS, Need.DRYNESS)
    both, marks = product("Niacinamide", "Ceramide NP"), product("Kojic Acid", "Tranexamic Acid")
    assert by_fit([marks, both], needs)[0] is both


def test_a_strong_active_for_the_second_named_concern_is_not_needless() -> None:
    needs = needs_of(PROFILE, (Concern.DRYNESS, Concern.FINE_LINES))
    plain = fit_of(product("Retinol"), needs_of(PROFILE, (Concern.DRYNESS,))).score
    assert fit_of(product("Retinol"), needs).score > plain + 10


def test_a_trace_at_the_end_counts_less_than_the_same_ingredient_near_the_start() -> None:
    start = product("Niacinamide", "Phenoxyethanol")
    trace = product("Phenoxyethanol", "Niacinamide")
    assert fit(start).score > fit(trace).score
    assert fit(trace).matches[0].low_amount and not fit(start).matches[0].low_amount


def test_after_place_15_an_ingredient_counts_less() -> None:
    filler = [f"Filler {number}" for number in range(15)]
    assert fit(product(*filler, "Niacinamide")).matches[0].low_amount


def test_an_ingredient_in_the_product_name_or_strong_in_tiny_amounts_is_not_a_trace() -> None:
    named = product("Phenoxyethanol", "Niacinamide", title="Niacinamide 10% Serum")
    assert not fit(named).matches[0].low_amount
    lines = replace(PROFILE, top_goal=Concern.FINE_LINES)
    assert not fit(product("Phenoxyethanol", "Retinol"), lines).matches[0].low_amount


def test_what_is_washed_off_counts_less_except_the_acids_tested_in_washes() -> None:
    acne = replace(PROFILE, top_goal=Concern.BREAKOUTS)
    leave = product("Niacinamide")
    wash = replace(leave, category=Category.CLEANSER)
    assert 0 < fit(wash, acne).score < fit(leave, acne).score
    salicylic = product("Salicylic Acid", category=Category.CLEANSER)
    assert fit(salicylic, acne).score > fit(wash, acne).score


def test_uv_filters_count_only_in_a_sunscreen() -> None:
    sun = replace(PROFILE, top_goal=Concern.SUN_PROTECTION)
    assert helped(product("Zinc Oxide", category=Category.SUNSCREEN), sun)
    assert not helped(product("Zinc Oxide", category=Category.MOISTURISER), sun)


def test_sensitive_skin_puts_a_product_with_fragrance_later_and_says_why() -> None:
    sensitive = replace(PROFILE, sensitive=Tri.YES)
    plain, scented = product("Niacinamide", price=2000), product("Niacinamide", "Parfum", price=500)
    assert by_fit([scented, plain], needs_of(sensitive)) == [plain, scented]
    assert any("fragrance" in note.lower() for note in fit(scented, sensitive).less_suited)
    assert by_fit([scented, plain], needs_of(PROFILE)) == [scented, plain]
    assert fit(scented).less_suited == ()


def test_dry_skin_puts_a_drying_cleanser_later() -> None:
    dry = replace(PROFILE, skin_type=SkinType.DRY)
    soft = product("Decyl Glucoside", category=Category.CLEANSER, price=2000)
    harsh = product("Sodium Lauryl Sulfate", category=Category.CLEANSER, price=500)
    assert by_fit([harsh, soft], needs_of(dry))[0] is soft


def test_each_need_is_shown_once_with_its_best_ingredients_first() -> None:
    found = fit(product("Tranexamic Acid", "Niacinamide", "Arbutin")).matches
    assert [match.need for match in found].count("dark_marks") == len(found) <= 2
    assert found[0].ingredient == "Niacinamide" and found[0].evidence == "good"


def test_a_product_named_after_the_ingredient_wins_over_one_that_only_has_it() -> None:
    only_has = product("Niacinamide", title="Snail Cream", price=400)
    named = product("Niacinamide", title="Niacinamide Serum", price=1500)
    assert by_fit([only_has, named], needs_of(PROFILE))[0] is named


def test_between_equals_the_one_without_a_needless_strong_active_comes_first() -> None:
    retinol = product("Niacinamide", "Retinol", price=400)
    simple = product("Niacinamide", price=1500)
    assert by_fit([retinol, simple], needs_of(PROFILE))[0] is simple
    lines = replace(PROFILE, top_goal=Concern.FINE_LINES)
    assert by_fit([simple, retinol], needs_of(lines))[0] is retinol


def test_the_same_strong_ingredient_in_two_products_is_noticed_but_not_a_trace_or_a_wash() -> None:
    serum = product("Azelaic Acid")
    assert used_twice([serum, product("Azelaic Acid")]) == ("Azelaic acid",)
    assert used_twice([serum, product("Phenoxyethanol", "Azelaic Acid")]) == ()
    assert used_twice([serum, product("Azelaic Acid", category=Category.CLEANSER)]) == ()
    assert used_twice([product("Niacinamide"), product("Niacinamide")]) == ()
