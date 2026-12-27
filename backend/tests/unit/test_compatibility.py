"""What the compatibility agent says is checked against the real lists, and code writes the text.
Also: picking a whole routine by fit instead of by price."""

from datetime import UTC, datetime
from uuid import uuid4

from app.domain.compatibility import Compared, RawNote, checked_notes, own_notes, pair_problems
from app.domain.product import Product
from app.domain.routine_composer import best_compatible, fits_in_a_plan
from app.domain.routine_rules import Category

NOW = datetime(2026, 12, 27, tzinfo=UTC)
C, M, S, T = Category.CLEANSER, Category.MOISTURISER, Category.SUNSCREEN, Category.TARGETED


def item(category: Category, *names: str, price: int = 1000, name: str = "Thing") -> Product:
    return Product(uuid4(), "", name, "COSRX", category, price, True, ("Water", *names), NOW, NOW)


SERUM = Compared("serum", "C Serum", ("Water", "Ascorbic Acid", "Niacinamide", "Glycerin"))
CREAM = Compared("cream", "My Cream", ("Water", "Niacinamide", "Glycerin", "Parfum"), in_use=True)
PLAIN = Compared("plain", "Plain Gel", ("Water", "Glycerin"), in_use=True)
ALL = (SERUM, CREAM, PLAIN)


def test_an_invented_clash_is_dropped() -> None:
    raw = [
        RawNote("serum", "plain", "may_irritate", "Ascorbic Acid"),  # nothing irritating in it
        RawNote("serum", "cream", "may_irritate", "Retinol"),  # not in the serum
        RawNote("serum", "cream", "may_irritate", "Water"),  # not an irritant
        RawNote("serum", "plain", "repeats", "Niacinamide"),  # not in the other one
        RawNote("serum", "cream", "repeats", "Glycerin"),  # in nearly every product
        RawNote("serum", "cream", "explodes", "Niacinamide"),
        RawNote("serum", "ghost", "repeats", "Niacinamide"),
        RawNote("serum", "serum", "repeats", "Niacinamide"),
        RawNote("cream", "plain", "repeats", "Glycerin"),
    ]
    assert checked_notes(raw, ALL) == []


def test_a_real_overlap_is_written_by_code() -> None:
    raw = [
        RawNote("serum", "cream", "repeats", "niacinamide"),
        RawNote("serum", "cream", "may_irritate", "ascorbic acid"),
    ]
    repeats, irritates = checked_notes(raw, ALL)
    assert "Niacinamide" in repeats.text and "My Cream" in repeats.text and not repeats.serious
    assert "Vitamin C" in irritates.text and irritates.serious


def test_a_product_in_use_is_never_the_one_marked() -> None:
    raw = [RawNote("cream", "serum", "repeats", "Niacinamide")]
    assert [note.id for note in checked_notes(raw, ALL)] == ["serum"]


def test_two_shown_products_that_clash_are_named_together() -> None:
    retinol, acid = item(T, "Retinol", name="R Serum"), item(M, "Glycolic Acid", name="A Cream")
    problems = pair_problems([retinol, acid])
    assert len(problems) == 1 and "R Serum" in problems[0] and "A Cream" in problems[0]
    assert pair_problems([retinol, item(M, "Ceramide NP")]) == []
    # Two of the same kind are a choice, not a routine.
    assert pair_problems([retinol, item(T, "Glycolic Acid")]) == []


# A whole routine


def test_a_strong_serum_may_be_in_a_plan_because_the_plan_has_a_sunscreen() -> None:
    assert fits_in_a_plan(item(T, "Retinol"))
    assert fits_in_a_plan(item(T, "Salicylic Acid"))
    assert fits_in_a_plan(item(C, "Sodium Lauryl Sulfate"))  # the plan has a moisturiser


def test_an_acid_or_retinoid_that_would_start_before_the_sunscreen_may_not() -> None:
    assert not fits_in_a_plan(item(C, "Salicylic Acid"))
    assert not fits_in_a_plan(item(M, "Retinol"))


def test_the_routine_with_the_best_fit_wins_not_the_cheapest() -> None:
    good, cheap = item(T, "Niacinamide", price=2000), item(T, price=300)
    pools = {C: [item(C)], M: [item(M)], S: [item(S)], T: [cheap, good]}
    pick = best_compatible(pools, {good.id: 48})
    assert pick.picks[T] is good and pick.empty == {}


def test_a_better_fit_that_clashes_is_not_taken() -> None:
    retinol, acid, soft = item(T, "Retinol"), item(M, "Glycolic Acid"), item(M)
    pools = {M: [acid, soft], S: [item(S)], T: [retinol]}
    pick = best_compatible(pools, {acid.id: 20, retinol.id: 48})
    assert pick.picks[M] is soft and pick.picks[T] is retinol


def test_a_gentle_product_far_down_the_list_is_still_tried() -> None:
    acids = [item(M, "Glycolic Acid") for _ in range(9)]
    soft = item(M)
    pick = best_compatible({M: [*acids, soft], S: [item(S)], T: [item(T, "Retinol")]}, {})
    assert pick.picks[M] is soft and T in pick.picks


def test_a_routine_does_not_use_the_same_strong_ingredient_twice() -> None:
    cream, soft = item(M, "Azelaic Acid"), item(M)
    serum = item(T, "Azelaic Acid")
    pick = best_compatible(
        {M: [cream, soft], S: [item(S)], T: [serum]}, {cream.id: 60, soft.id: 0, serum.id: 60}
    )
    assert pick.picks[M] is soft and pick.picks[T] is serum


def test_code_notes_a_double_ingredient_also_without_the_agent() -> None:
    serum = Compared("s", "C Serum", ("Ascorbic Acid", "Niacinamide"))
    cream = Compared("c", "C Cream", ("Ascorbic Acid", "Niacinamide"), in_use=True)
    notes = checked_notes(own_notes([cream, serum]), [cream, serum])
    assert [(note.id, note.serious) for note in notes] == [("s", False)]
    assert "Vitamin C" in notes[0].text


def test_products_offered_as_alternatives_are_not_compared_with_each_other() -> None:
    other = Compared("other", "Other C Serum", ("Ascorbic Acid",))
    raw = [
        RawNote("serum", "other", "repeats", "Ascorbic Acid"),
        RawNote("serum", "other", "may_irritate", "Ascorbic Acid"),
        *own_notes([CREAM, SERUM, other]),
    ]
    assert checked_notes(raw, [CREAM, SERUM, other]) == []
