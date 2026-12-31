"""Outcomes of the safety check, the ingredient tags, and what a check excludes.

`Exclusions` is read on its own by later features (the routine check, the product search), so
it holds only plain data: tag names from the domain model, two flags, two preferences and
fixed notes. The ingredient name lists that belong to each tag come with feature B.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class Outcome(StrEnum):
    EMERGENCY = "EMERGENCY"
    SEE_DERMATOLOGIST = "SEE_DERMATOLOGIST"
    PROCEED_WITH_CAUTION = "PROCEED_WITH_CAUTION"
    PROCEED = "PROCEED"


_STRENGTH = {
    Outcome.EMERGENCY: 3,
    Outcome.SEE_DERMATOLOGIST: 2,
    Outcome.PROCEED_WITH_CAUTION: 1,
    Outcome.PROCEED: 0,
}


def strongest(outcomes: Iterable[Outcome]) -> Outcome:
    """The strongest outcome wins. No fired rule means PROCEED."""
    return max(outcomes, key=_STRENGTH.__getitem__, default=Outcome.PROCEED)


def is_stop(outcome: Outcome) -> bool:
    return outcome in (Outcome.EMERGENCY, Outcome.SEE_DERMATOLOGIST)


class IngredientTag(StrEnum):
    RETINOID = "RETINOID"
    EXFOLIATING_ACID = "EXFOLIATING_ACID"
    SALICYLIC_ACID = "SALICYLIC_ACID"
    HYDROQUINONE = "HYDROQUINONE"
    BENZOYL_PEROXIDE = "BENZOYL_PEROXIDE"
    VITAMIN_C = "VITAMIN_C"
    DRYING_CLEANSING_AGENT = "DRYING_CLEANSING_AGENT"
    FRAGRANCE = "FRAGRANCE"
    MINERAL_UV_FILTER = "MINERAL_UV_FILTER"
    PREGNANCY_AVOID = "PREGNANCY_AVOID"
    PREGNANCY_PREFERRED = "PREGNANCY_PREFERRED"


@dataclass(frozen=True)
class Exclusions:
    excluded_tags: frozenset[IngredientTag] = frozenset()
    # No product in the TARGETED category, and none with a retinoid, acid, hydroquinone or
    # benzoyl peroxide ("basics only").
    no_targeted_actives: bool = False
    # Also no product sold as a treatment, and only sunscreens that state SPF 30 or more.
    gentle_only: bool = False
    prefer_mineral_sunscreen: bool = False
    prefer_pregnancy_preferred: bool = False
    notes: tuple[str, ...] = ()

    def merged(self, other: "Exclusions") -> "Exclusions":
        notes = self.notes + tuple(note for note in other.notes if note not in self.notes)
        return Exclusions(
            excluded_tags=self.excluded_tags | other.excluded_tags,
            no_targeted_actives=self.no_targeted_actives or other.no_targeted_actives,
            gentle_only=self.gentle_only or other.gentle_only,
            prefer_mineral_sunscreen=self.prefer_mineral_sunscreen
            or other.prefer_mineral_sunscreen,
            prefer_pregnancy_preferred=(
                self.prefer_pregnancy_preferred or other.prefer_pregnancy_preferred
            ),
            notes=notes,
        )


EMPTY_EXCLUSIONS = Exclusions()


@dataclass(frozen=True)
class StoredAssessment:
    """One saved safety check: rule ids and answers, never free text."""

    id: UUID
    user_id: UUID
    session_hash: str
    outcome: Outcome
    rule_ids: tuple[str, ...]
    rules_version: str
    answers: dict[str, Any]
    created_at: datetime
