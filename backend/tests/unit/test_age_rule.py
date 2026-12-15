import pytest

from app.domain.age_rule import AgeBand, is_allowed


def test_under_18_is_not_allowed() -> None:
    assert is_allowed(AgeBand.UNDER_18) is False


@pytest.mark.parametrize("band", [AgeBand.FROM_18_TO_49, AgeBand.FROM_50])
def test_18_and_over_are_allowed(band: AgeBand) -> None:
    assert is_allowed(band) is True


def test_band_names_match_the_domain_model() -> None:
    assert {band.value for band in AgeBand} == {"under-18", "18-49", "50+"}
