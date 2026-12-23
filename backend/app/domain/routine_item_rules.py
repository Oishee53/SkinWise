"""Routine item status changes (doc 03), the patch test (R-PATCH-01), check-in dates and the
plan order of a from-scratch routine. The clock is always an input."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from app.domain.routine_rules import Category
from app.domain.skin_profile import Concern

PATCH_MIN_DAYS = 7
PATCH_MAX_DAYS = 10
WEEK = timedelta(weeks=1)


class RoutineStatus(StrEnum):
    PLANNED = "PLANNED"
    PATCH_TESTING = "PATCH_TESTING"
    IN_USE = "IN_USE"
    STOPPED = "STOPPED"


class ItemSource(StrEnum):
    OWN = "OWN"
    APP = "APP"


_ALLOWED: dict[RoutineStatus, frozenset[RoutineStatus]] = {
    RoutineStatus.PLANNED: frozenset({RoutineStatus.PATCH_TESTING, RoutineStatus.STOPPED}),
    RoutineStatus.PATCH_TESTING: frozenset({RoutineStatus.IN_USE, RoutineStatus.STOPPED}),
    RoutineStatus.IN_USE: frozenset({RoutineStatus.STOPPED}),
    RoutineStatus.STOPPED: frozenset(),  # final (a report undo is handled on its own)
}


def can_change(current: RoutineStatus, target: RoutineStatus) -> bool:
    return target in _ALLOWED[current]


def days_elapsed(started: datetime, now: datetime) -> int:
    return max(0, (now - started).days)


def patch_day(started: datetime, now: datetime) -> int:
    """Day N of the test: day 1 is the day it began."""
    return days_elapsed(started, now) + 1


def patch_test_done(started: datetime, now: datetime) -> bool:
    """ "Start using" is allowed once 7 full days have passed (the test lasts 7 to 10 days)."""
    return now - started >= timedelta(days=PATCH_MIN_DAYS)


def checkin_offsets(category: Category, top_goal: Concern) -> tuple[timedelta, ...]:
    """Counted from the day the user started using the product (feature D README).

    Basic products: day 10. A targeted product by top goal: breakouts weeks 6 and 12, dark
    marks week 8, anything else week 6.
    """
    if category is not Category.TARGETED:
        return (timedelta(days=10),)
    if top_goal is Concern.BREAKOUTS:
        return (6 * WEEK, 12 * WEEK)
    if top_goal is Concern.DARK_MARKS:
        return (8 * WEEK,)
    return (6 * WEEK,)


class CheckinAnswer(StrEnum):
    WORKING_WELL = "working_well"
    NO_CHANGE = "no_change"
    IRRITATION = "irritation"
    STOPPED = "stopped"


class NextStep(StrEnum):
    DONE = "done"
    KEEP_GOING = "keep_going"
    SEE_DERMATOLOGIST = "see_dermatologist"
    OPEN_REACTION = "open_reaction"
    FIND_ANOTHER = "find_another"


@dataclass(frozen=True)
class CheckinOutcome:
    step: NextStep
    message: str
    next_due_in: timedelta | None = None  # a further check-in date, if any
    rule_id: str | None = None


ACNE_LIMIT = 8 * WEEK
DARK_MARKS_NOTE = "Dark marks usually take months to fade."


def checkin_outcome(
    answer: CheckinAnswer, category: Category, top_goal: Concern, in_use_for: timedelta
) -> CheckinOutcome:
    """What an answer does (slice 7a). R-DERM-05 only for acne: a targeted product, top goal
    breakouts, 8 weeks or more."""
    if answer is CheckinAnswer.WORKING_WELL:
        return CheckinOutcome(NextStep.DONE, "Good. You can choose another product now.")
    if answer is CheckinAnswer.IRRITATION:
        return CheckinOutcome(NextStep.OPEN_REACTION, "Tell us what happened.")
    if answer is CheckinAnswer.STOPPED:
        return CheckinOutcome(NextStep.FIND_ANOTHER, "We stopped it and will not suggest it again.")
    is_acne = category is Category.TARGETED and top_goal is Concern.BREAKOUTS
    if is_acne and in_use_for >= ACNE_LIMIT:
        return CheckinOutcome(
            NextStep.SEE_DERMATOLOGIST,
            "Acne that is not better after 8 weeks of treatment should be seen by a dermatologist.",
            rule_id="R-DERM-05",
        )
    if is_acne:
        return CheckinOutcome(NextStep.KEEP_GOING, "Keep going. We will ask again later.")
    note = f" {DARK_MARKS_NOTE}" if top_goal is Concern.DARK_MARKS else ""
    return CheckinOutcome(
        NextStep.KEEP_GOING, f"Keep going. We will ask again in 8 weeks.{note}", 8 * WEEK
    )


PLAN_ORDER = (Category.CLEANSER, Category.MOISTURISER, Category.SUNSCREEN, Category.TARGETED)
UNLOCKING_ANSWERS = frozenset({CheckinAnswer.WORKING_WELL, CheckinAnswer.NO_CHANGE})


@dataclass(frozen=True)
class PlanStep:
    order: int
    status: RoutineStatus
    first_checkin: CheckinAnswer | None


def step_unlocked(steps: Sequence[PlanStep], order: int) -> bool:
    """Every earlier step has had a first check-in of "working well" or "no change yet", or is
    stopped. A stopped step never locks the plan (slice 5b)."""
    for step in steps:
        if step.order >= order:
            continue
        if step.status is RoutineStatus.STOPPED:
            continue
        if step.first_checkin not in UNLOCKING_ANSWERS:
            return False
    return True
