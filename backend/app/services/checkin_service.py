"""Check-ins (slice 7a). The warning-sign question comes first; an answer then follows fixed
outcomes. "It stopped" excludes the product; R-DERM-05 records a stop."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.reaction_rules import REACTION_SIGN_RULE
from app.domain.records import Checkin, ExclusionReason, RoutineItem
from app.domain.routine_item_rules import (
    CheckinAnswer,
    CheckinOutcome,
    NextStep,
    RoutineStatus,
    checkin_outcome,
)
from app.domain.skin_profile import Concern
from app.services.assessment_service import AssessmentService
from app.services.ports import Repos
from app.services.refusal import Refused, not_found
from app.services.routine_context import item_label, products_of, typed_key

MAX_NOTE = 300


@dataclass(frozen=True)
class DueCheckin:
    checkin: Checkin
    item: RoutineItem
    label: str


@dataclass(frozen=True)
class CheckinResult:
    outcome: CheckinOutcome
    stop_rule_id: str | None = None  # a warning sign or R-DERM-05: show the stop screen


class CheckinService:
    def __init__(self, repos: Repos, assessments: AssessmentService, now: datetime) -> None:
        self._repos = repos
        self._assessments = assessments
        self._now = now

    def due(self, user_id: UUID) -> list[DueCheckin]:
        checkins = self._repos.checkins.due(user_id, self._now)
        items = {i.id: i for i in self._repos.routine.for_user(user_id)}
        products = products_of(self._repos, list(items.values()))
        return [
            DueCheckin(c, items[c.routine_item_id], item_label(items[c.routine_item_id], products))
            for c in checkins
            if c.routine_item_id in items
        ]

    def answer(
        self,
        user_id: UUID,
        session_hash: str,
        checkin_id: UUID,
        warning_sign: str | None,
        answer: CheckinAnswer | None,
        note: str | None,
    ) -> CheckinResult:
        checkin = self._repos.checkins.get(user_id, checkin_id)
        if checkin is None:
            raise not_found("That check-in")
        if checkin.answered_at is not None:
            raise Refused(409, "already_answered", "This check-in is already answered.", "")
        if checkin.due_at > self._now:
            raise Refused(409, "not_due", "This check-in is not due yet.", "")
        item = self._repos.routine.get(user_id, checkin.routine_item_id)
        if item is None or item.status is not RoutineStatus.IN_USE:
            raise Refused(409, "item_not_in_use", "This product is no longer in use.", "")
        if note is not None and len(note) > MAX_NOTE:
            raise Refused(422, "note_length", "Write at most 300 characters.", "Shorten it.")

        if warning_sign is not None:
            return self._warning_sign(user_id, session_hash, checkin, item, warning_sign)
        if answer is None:
            raise Refused(422, "answer_required", "Choose an answer.", "Try again.")

        stored = self._repos.profiles.get(user_id)
        top_goal = stored.profile.top_goal if stored else Concern.SUN_PROTECTION
        in_use_for = self._now - (item.in_use_since or self._now)
        outcome = checkin_outcome(answer, item.category, top_goal, in_use_for)
        details: dict[str, Any] | None = {"note": note.strip()} if note and note.strip() else None
        self._repos.checkins.answer(checkin.id, answer, details, self._now)

        if answer is CheckinAnswer.STOPPED:
            self._stop(user_id, item, ExclusionReason.STOPPED)
        if outcome.next_due_in is not None:
            self._repos.checkins.add(
                user_id,
                item.id,
                self._repos.checkins.next_sequence(item.id),
                self._now + outcome.next_due_in,
            )
        if outcome.step is NextStep.SEE_DERMATOLOGIST and outcome.rule_id:
            self._assessments.record_stop(
                user_id, session_hash, (outcome.rule_id,), "checkin", self._now
            )
            return CheckinResult(outcome, stop_rule_id=outcome.rule_id)
        return CheckinResult(outcome)

    def delete_details(self, user_id: UUID, checkin_id: UUID) -> None:
        checkin = self._repos.checkins.get(user_id, checkin_id)
        if checkin is None:
            raise not_found("That check-in")
        self._repos.checkins.clear_details(checkin.id)

    def history(self, user_id: UUID) -> list[Checkin]:
        return [c for c in self._repos.checkins.for_user(user_id) if c.answered_at is not None]

    def _warning_sign(
        self, user_id: UUID, session_hash: str, checkin: Checkin, item: RoutineItem, sign: str
    ) -> CheckinResult:
        rule_id = REACTION_SIGN_RULE.get(sign)
        if rule_id is None:
            raise Refused(422, "unknown_sign", "That warning sign is not on the list.", "")
        self._assessments.record_stop(user_id, session_hash, (rule_id,), "checkin", self._now)
        self._repos.checkins.answer(
            checkin.id, CheckinAnswer.STOPPED, {"warning_sign": sign}, self._now
        )
        self._stop(user_id, item, ExclusionReason.RED_FLAG)
        outcome = CheckinOutcome(NextStep.FIND_ANOTHER, "Stop using it now.", rule_id=rule_id)
        return CheckinResult(outcome, stop_rule_id=rule_id)

    def _stop(self, user_id: UUID, item: RoutineItem, reason: ExclusionReason) -> None:
        self._repos.routine.stop(item, self._now)
        self._repos.history.add_exclusion(
            user_id,
            item.product_id,
            None if item.product_id else typed_key(item.typed_name),
            reason,
            self._now,
        )
