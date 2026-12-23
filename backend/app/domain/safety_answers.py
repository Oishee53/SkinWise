"""The answers of the safety check: fixed value sets and the health answers."""

from dataclasses import dataclass
from enum import StrEnum


class Answer(StrEnum):
    YES = "yes"
    NO = "no"
    SKIP = "skip"


class WarningSign(StrEnum):
    """The twelve warning-sign questions. Required, never pre-filled, never skipped."""

    FACE_SWELLING = "face_swelling"
    BREATHING = "breathing"
    EYE_INJURY = "eye_injury"
    FAINT_WITH_SWELLING = "faint_with_swelling"
    BLISTERING_RASH = "blistering_rash"
    NON_FADING_RASH = "non_fading_rash"
    HOT_SWOLLEN_WITH_FEVER = "hot_swollen_with_fever"
    PAINFUL_SWELLING_OR_FEVER = "painful_swelling_or_fever"
    FAST_SPREADING_RASH = "fast_spreading_rash"
    CHANGED_MOLE = "changed_mole"
    DEEP_PAINFUL_SPOTS = "deep_painful_spots"
    ACNE_NOT_BETTER = "acne_not_better"


class Condition(StrEnum):
    ECZEMA = "eczema"
    ROSACEA = "rosacea"
    PERIORAL_DERMATITIS = "perioral_dermatitis"
    OTHER = "other"


@dataclass(frozen=True)
class ConditionsAnswer:
    """The known-skin-condition question: several choices, none (empty), or skipped."""

    selected: frozenset[Condition] = frozenset()
    skipped: bool = False

    def __post_init__(self) -> None:
        if self.skipped and self.selected:
            raise ValueError("a skipped condition answer cannot also select conditions")


@dataclass(frozen=True)
class HealthAnswers:
    pregnant: Answer
    prescription: Answer
    isotretinoin_now: Answer
    isotretinoin_finished: Answer
    procedure: Answer
    conditions: ConditionsAnswer


class MissingAnswers(ValueError):
    """A required answer is missing. A missing warning sign is never read as "no"."""


class SkipNotAllowed(ValueError):
    """Warning signs and "taking isotretinoin now" cannot be skipped."""
