from itertools import combinations

import pytest

from app.domain.safety_outcome import (
    EMPTY_EXCLUSIONS,
    Exclusions,
    IngredientTag,
    Outcome,
    is_stop,
    strongest,
)

ORDER = [
    Outcome.EMERGENCY,
    Outcome.SEE_DERMATOLOGIST,
    Outcome.PROCEED_WITH_CAUTION,
    Outcome.PROCEED,
]


@pytest.mark.parametrize(("stronger", "weaker"), list(combinations(ORDER, 2)))
def test_the_strongest_outcome_wins_in_every_pair(stronger: Outcome, weaker: Outcome) -> None:
    assert strongest([weaker, stronger]) is stronger
    assert strongest([stronger, weaker]) is stronger


def test_no_fired_rule_means_proceed() -> None:
    assert strongest([]) is Outcome.PROCEED


def test_only_emergency_and_see_dermatologist_are_stops() -> None:
    assert [is_stop(outcome) for outcome in ORDER] == [True, True, False, False]


def test_the_outcome_names_match_the_domain_model() -> None:
    assert [outcome.value for outcome in ORDER] == [
        "EMERGENCY",
        "SEE_DERMATOLOGIST",
        "PROCEED_WITH_CAUTION",
        "PROCEED",
    ]


def test_the_ingredient_tags_match_the_domain_model() -> None:
    assert {tag.value for tag in IngredientTag} == {
        "RETINOID",
        "EXFOLIATING_ACID",
        "SALICYLIC_ACID",
        "HYDROQUINONE",
        "BENZOYL_PEROXIDE",
        "VITAMIN_C",
        "DRYING_CLEANSING_AGENT",
        "FRAGRANCE",
        "MINERAL_UV_FILTER",
        "PREGNANCY_AVOID",
        "PREGNANCY_PREFERRED",
    }


def test_merging_exclusions_adds_tags_keeps_flags_and_lists_each_note_once() -> None:
    first = Exclusions(
        excluded_tags=frozenset({IngredientTag.RETINOID}),
        prefer_mineral_sunscreen=True,
        notes=("Ask your doctor.",),
    )
    second = Exclusions(
        excluded_tags=frozenset({IngredientTag.FRAGRANCE}),
        no_targeted_actives=True,
        notes=("Ask your doctor.", "Ask your prescriber."),
    )

    merged = first.merged(second)

    assert merged.excluded_tags == {IngredientTag.RETINOID, IngredientTag.FRAGRANCE}
    assert merged.no_targeted_actives is True
    assert merged.prefer_mineral_sunscreen is True
    assert merged.prefer_pregnancy_preferred is False
    assert merged.notes == ("Ask your doctor.", "Ask your prescriber.")


def test_merging_with_nothing_changes_nothing() -> None:
    exclusions = Exclusions(excluded_tags=frozenset({IngredientTag.RETINOID}))

    assert exclusions.merged(EMPTY_EXCLUSIONS) == exclusions
    assert EMPTY_EXCLUSIONS.merged(exclusions) == exclusions
