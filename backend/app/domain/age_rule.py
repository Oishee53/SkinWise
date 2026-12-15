"""R-AGE-01: SkinWise is for adults. Under 18 is turned away and nothing is stored."""

from enum import StrEnum


class AgeBand(StrEnum):
    UNDER_18 = "under-18"
    FROM_18_TO_49 = "18-49"
    FROM_50 = "50+"


def is_allowed(band: AgeBand) -> bool:
    return band is not AgeBand.UNDER_18
