from datetime import UTC, datetime
from typing import Any

import pytest

from app.domain.common_allergens import COMMON_ALLERGENS
from app.domain.skin_profile import (
    MAX_AVOID_ENTRIES,
    MAX_AVOID_LENGTH,
    MAX_BUDGET_BDT,
    Concern,
    ProfileInvalid,
    SkinType,
    Tri,
    Weather,
    build_profile,
    default_weather,
    normalise_entry,
)


def valid(**changes: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "skin_type": "oily",
        "acne_prone": "yes",
        "dehydrated": "no",
        "sensitive": "not_sure",
        "top_goal": "breakouts",
        "other_concerns": ["dark_marks"],
        "weather": "hot_humid",
        "air_conditioning": True,
        "avoid_list": [],
        "budget_bdt": 1500,
    }
    return {**fields, **changes}


def build(**changes: Any):  # type: ignore[no-untyped-def]
    return build_profile(**valid(**changes))


# 1 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field", ["skin_type", "acne_prone", "dehydrated", "sensitive", "top_goal", "weather"]
)
def test_a_value_outside_the_allowed_set_is_refused(field: str) -> None:
    with pytest.raises(ProfileInvalid):
        build(**{field: "purple"})


def test_an_other_concern_outside_the_allowed_set_is_refused() -> None:
    with pytest.raises(ProfileInvalid):
        build(other_concerns=["purple"])


def test_the_allowed_values_match_the_design() -> None:
    assert {item.value for item in SkinType} == {"oily", "dry", "combination", "normal", "not_sure"}
    assert {item.value for item in Tri} == {"yes", "no", "not_sure"}
    assert {item.value for item in Weather} == {"hot_humid", "cool_dry"}
    assert {item.value for item in Concern} == {
        "breakouts",
        "dark_marks",
        "dryness",
        "oiliness",
        "uneven_dull",
        "fine_lines",
        "sun_protection",
    }


def test_more_than_two_other_concerns_are_refused() -> None:
    with pytest.raises(ProfileInvalid):
        build(other_concerns=["dark_marks", "dryness", "oiliness"])


def test_the_same_concern_twice_or_the_top_goal_again_is_refused() -> None:
    with pytest.raises(ProfileInvalid):
        build(other_concerns=["dryness", "dryness"])
    with pytest.raises(ProfileInvalid):
        build(top_goal="breakouts", other_concerns=["breakouts"])


def test_two_other_concerns_and_none_are_fine() -> None:
    assert len(build(other_concerns=["dryness", "oiliness"]).other_concerns) == 2
    assert build(other_concerns=[]).other_concerns == ()


# 2 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("budget", [0, -1, -500, MAX_BUDGET_BDT + 1, 10**12])
def test_a_budget_of_zero_negative_or_absurd_is_refused(budget: int) -> None:
    with pytest.raises(ProfileInvalid):
        build(budget_bdt=budget)


@pytest.mark.parametrize("budget", [True, 12.5, "1500", None])
def test_a_budget_that_is_not_a_whole_number_is_refused(budget: object) -> None:
    with pytest.raises(ProfileInvalid):
        build(budget_bdt=budget)


@pytest.mark.parametrize("budget", [1, MAX_BUDGET_BDT])
def test_the_smallest_and_largest_budgets_are_fine(budget: int) -> None:
    assert build(budget_bdt=budget).budget_bdt == budget


# 3 ---------------------------------------------------------------------------------------


def test_more_than_30_avoid_entries_are_refused() -> None:
    assert MAX_AVOID_ENTRIES == 30
    assert len(build(avoid_list=[f"thing {n}" for n in range(30)]).avoid_list) == 30
    with pytest.raises(ProfileInvalid):
        build(avoid_list=[f"thing {n}" for n in range(31)])


def test_an_avoid_entry_over_60_characters_is_refused() -> None:
    assert MAX_AVOID_LENGTH == 60
    assert build(avoid_list=["x" * 60]).avoid_list[0].text == "x" * 60
    with pytest.raises(ProfileInvalid):
        build(avoid_list=["x" * 61])


def test_an_avoid_entry_with_a_control_or_hidden_character_is_refused() -> None:
    for bad in ["bad\x00entry", "bad\nentry", "bad​entry"]:
        with pytest.raises(ProfileInvalid):
            build(avoid_list=[bad])


def test_the_error_message_does_not_repeat_what_the_user_typed() -> None:
    with pytest.raises(ProfileInvalid) as error:
        build(avoid_list=["private-entry-" + "x" * 80])

    assert "private-entry" not in str(error.value)


def test_blank_avoid_entries_are_dropped() -> None:
    assert build(avoid_list=["", "   ", "a note"]).avoid_list[0].text == "a note"
    assert len(build(avoid_list=["", "   "]).avoid_list) == 0


# 7 ---------------------------------------------------------------------------------------


def test_a_known_avoid_name_is_recognised_whatever_the_capitals_and_spaces() -> None:
    name = COMMON_ALLERGENS[0]

    entry = build(avoid_list=[f"  {name.upper()}  "]).avoid_list[0]

    assert entry.recognised is True
    assert entry.text == name.upper()


def test_an_unknown_entry_is_kept_as_typed_and_flagged_not_recognised() -> None:
    entry = build(avoid_list=["Mystery   Oil"]).avoid_list[0]

    assert entry.text == "Mystery Oil"  # inner spaces tidied, capitals kept
    assert entry.recognised is False


def test_the_same_entry_with_other_capitals_or_spaces_is_merged() -> None:
    entries = build(avoid_list=["Mystery Oil", "mystery oil", " MYSTERY   OIL "]).avoid_list

    assert [entry.text for entry in entries] == ["Mystery Oil"]


def test_a_look_alike_wide_character_entry_is_merged_with_the_plain_one() -> None:
    entries = build(avoid_list=["Mystery Oil", "Ｍystery Oil"]).avoid_list

    assert len(entries) == 1


def test_normalising_an_entry_ignores_capitals_and_spaces() -> None:
    assert normalise_entry("  A   b ") == normalise_entry("a B")


# 8 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        (datetime(2026, 12, 15, 12, 0, tzinfo=UTC), Weather.COOL_DRY),
        (datetime(2026, 7, 15, 12, 0, tzinfo=UTC), Weather.HOT_HUMID),
        (datetime(2026, 1, 10, 12, 0, tzinfo=UTC), Weather.COOL_DRY),
        (datetime(2026, 2, 28, 12, 0, tzinfo=UTC), Weather.COOL_DRY),
        (datetime(2026, 3, 1, 12, 0, tzinfo=UTC), Weather.HOT_HUMID),
        (datetime(2026, 10, 31, 12, 0, tzinfo=UTC), Weather.HOT_HUMID),
        (datetime(2026, 11, 1, 12, 0, tzinfo=UTC), Weather.COOL_DRY),
        # Bangladesh is 6 hours ahead of UTC: late on 31 October in UTC is 1 November there.
        (datetime(2026, 10, 31, 20, 0, tzinfo=UTC), Weather.COOL_DRY),
        (datetime(2026, 2, 28, 20, 0, tzinfo=UTC), Weather.HOT_HUMID),
    ],
)
def test_the_default_weather_follows_the_month_in_bangladesh(
    moment: datetime, expected: Weather
) -> None:
    assert default_weather(moment) is expected


# the pick-list -----------------------------------------------------------------------------


def test_the_pick_list_has_unique_short_names() -> None:
    keys = [normalise_entry(name) for name in COMMON_ALLERGENS]

    assert len(COMMON_ALLERGENS) >= 10
    assert len(keys) == len(set(keys))
    assert all(0 < len(name) <= MAX_AVOID_LENGTH for name in COMMON_ALLERGENS)


def test_every_pick_list_name_is_accepted_and_recognised() -> None:
    entries = build(avoid_list=list(COMMON_ALLERGENS)).avoid_list

    assert len(entries) == len(COMMON_ALLERGENS)
    assert all(entry.recognised for entry in entries)


# defaults ----------------------------------------------------------------------------------


def test_the_optional_answers_may_be_not_sure_or_empty() -> None:
    profile = build_profile(
        skin_type="not_sure",
        acne_prone="not_sure",
        dehydrated="not_sure",
        sensitive="not_sure",
        top_goal="dryness",
        other_concerns=[],
        weather="cool_dry",
        air_conditioning=None,
        avoid_list=[],
        budget_bdt=800,
    )

    assert profile.air_conditioning is None
    assert profile.avoid_list == ()
