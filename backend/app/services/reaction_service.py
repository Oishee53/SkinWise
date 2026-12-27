"""Reaction reports (slices 6b and 6c). Every report is saved without a "save" button (D-14).

Safety first: a tapped warning sign, a keyword hit or a sign the AI found always asks or stops;
nothing can clear a flag except the user's own explicit "no". The AI only reads a message into
fixed fields; fixed rules and fixed text do the rest (D-22).
"""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from app.domain.ai_checks import InvalidAiAnswer, ReadReaction, check_reaction_read
from app.domain.reaction_rules import (
    EMERGENCY_SIGNS,
    REACTION_SIGN_RULE,
    Onset,
    Symptom,
    strongest_rule,
)
from app.domain.records import ExclusionReason, ReactionReport, RoutineItem
from app.domain.routine_item_rules import RoutineStatus
from app.domain.warning_words import keyword_signs
from app.services.ai_service import AiService
from app.services.assessment_service import AssessmentService
from app.services.ports import ReactionReadAnswer, ReactionReadRequest, Repos
from app.services.refusal import Refused, not_found
from app.services.routine_context import item_label, products_of, typed_key

MAX_MESSAGE = 500


class ResultKind(StrEnum):
    STOP = "stop"  # emergency or doctor screen
    QUESTION = "question"  # the explicit yes/no safety question is waiting
    RECORDED = "recorded"  # saved, the item stopped, fixed advice
    NEEDS_PICK = "needs_pick"  # saved, the user picks the product or symptoms
    OFF_TOPIC = "off_topic"


@dataclass(frozen=True)
class PickedDetails:
    item_id: UUID | None
    symptoms: tuple[Symptom, ...]
    onset: Onset | None
    strength: int | None
    eased_after_washing: bool | None


@dataclass(frozen=True)
class ReactionResult:
    kind: ResultKind
    report: ReactionReport | None
    rule_id: str | None = None
    signs: tuple[str, ...] = ()
    notice: str | None = None


class ReactionService:
    def __init__(
        self, repos: Repos, assessments: AssessmentService, ai: AiService, now: datetime
    ) -> None:
        self._repos = repos
        self._assessments = assessments
        self._ai = ai
        self._now = now

    # Entry points

    def report_sign(
        self, user_id: UUID, session_hash: str, sign: str, item_id: UUID | None
    ) -> ReactionResult:
        """A tapped warning sign: record the stop, then stop and exclude the product."""
        if sign not in REACTION_SIGN_RULE:
            raise Refused(
                422, "unknown_sign", "That warning sign is not on the list.", "Try again."
            )
        report = self._new_report(user_id, None, "PICK")
        return self._red_flag(user_id, session_hash, report, REACTION_SIGN_RULE[sign], item_id)

    def report_picked(self, user_id: UUID, details: PickedDetails) -> ReactionResult:
        if details.item_id is None:
            raise Refused(422, "product_required", "Choose the product.", "Pick it from the list.")
        if not details.symptoms:
            raise Refused(422, "symptom_required", "Choose at least one symptom.", "Try again.")
        report = self._new_report(user_id, None, "PICK")
        return self._apply_details(user_id, report, details)

    def report_message(self, user_id: UUID, session_hash: str, message: str) -> ReactionResult:
        """Saves the message first; the keyword check runs before any AI call (slice 6c)."""
        text = " ".join(message.split())
        if not text or len(text) > MAX_MESSAGE:
            raise Refused(422, "message_length", "Write 1 to 500 characters.", "Shorten it.")
        report = self._new_report(user_id, text, "NONE")
        hits = keyword_signs(text)
        if hits:
            waiting = replace(report, question_waiting=True, waiting_signs=hits, read_by="KEYWORD")
            self._repos.history.save_report(waiting)
            return ReactionResult(ResultKind.QUESTION, waiting, signs=hits)
        return self._read(user_id, report)

    def ask_emergency(self, user_id: UUID, message: str) -> ReactionReport:
        """The AI thinks this may be an emergency, but not which one: ask about all of them."""
        report = replace(
            self._new_report(user_id, message, "AI"),
            question_waiting=True,
            waiting_signs=EMERGENCY_SIGNS,
        )
        self._repos.history.save_report(report)
        return report

    def answer_question(
        self, user_id: UUID, session_hash: str, report_id: UUID, has_sign: bool
    ) -> ReactionResult:
        report = self._report(user_id, report_id)
        if not report.question_waiting:
            raise Refused(409, "no_question", "There is no question waiting.", "Go back.")
        if has_sign:
            rule = strongest_rule(list(report.waiting_signs))
            cleared = replace(report, question_waiting=False)
            return self._red_flag(user_id, session_hash, cleared, rule, report.routine_item_id)
        cleared = replace(report, question_waiting=False, waiting_signs=())
        self._repos.history.save_report(cleared)
        if cleared.read_by == "AI":
            return self._needs_or_apply(user_id, cleared, None)
        return self._read(user_id, cleared)

    def correct(self, user_id: UUID, report_id: UUID, details: PickedDetails) -> ReactionResult:
        """Pick or correct the product and symptoms. After a red flag nothing is restored."""
        report = self._report(user_id, report_id)
        if report.question_waiting:
            raise Refused(409, "question_waiting", "Answer the safety question first.", "")
        if report.red_flag:
            if details.item_id is None or details.symptoms:
                raise Refused(
                    409,
                    "red_flag_report",
                    "A report with a warning sign cannot be changed.",
                    "You can still delete it, or say which product it was.",
                )
            return self._name_red_flag_product(user_id, report, details.item_id)
        if details.item_id is not None and details.item_id != report.routine_item_id:
            self._restore(user_id, report)
            report = replace(report, routine_item_id=None, earlier_status=None)
        merged = PickedDetails(
            item_id=details.item_id or report.routine_item_id,
            symptoms=details.symptoms or tuple(Symptom(s) for s in report.symptoms),
            onset=details.onset,
            strength=details.strength,
            eased_after_washing=details.eased_after_washing,
        )
        return self._apply_details(user_id, report, merged)

    def delete(self, user_id: UUID, report_id: UUID) -> None:
        report = self._report(user_id, report_id)
        if report.question_waiting:
            raise Refused(409, "question_waiting", "Answer the safety question first.", "")
        if not report.red_flag:
            self._restore(user_id, report)  # after a red flag the exclusion stays (R-HIST-01)
        self._repos.history.delete_report(user_id, report_id)

    def reports(self, user_id: UUID) -> list[ReactionReport]:
        return self._repos.history.reports(user_id)

    # Steps

    def _new_report(self, user_id: UUID, message: str | None, read_by: str) -> ReactionReport:
        report = ReactionReport(
            id=uuid4(),
            user_id=user_id,
            message=message,
            routine_item_id=None,
            product_id=None,
            normalised_name=None,
            product_label=None,
            earlier_status=None,
            symptoms=(),
            onset=None,
            strength=None,
            eased_after_washing=None,
            red_flag=False,
            red_flag_rule_id=None,
            question_waiting=False,
            waiting_signs=(),
            read_by=read_by,
            created_at=self._now,
        )
        self._repos.history.add_report(report)
        return report

    def _report(self, user_id: UUID, report_id: UUID) -> ReactionReport:
        report = self._repos.history.report(user_id, report_id)
        if report is None:
            raise not_found("That report")
        return report

    def _red_flag(
        self,
        user_id: UUID,
        session_hash: str,
        report: ReactionReport,
        rule_id: str,
        item_id: UUID | None,
    ) -> ReactionResult:
        self._assessments.record_stop(user_id, session_hash, (rule_id,), "reaction", self._now)
        items = self._repos.routine.for_user(user_id)
        item = next((i for i in items if i.id == item_id), None) if item_id else None
        if item is None and item_id is None:
            item = next((i for i in items if i.status is RoutineStatus.PATCH_TESTING), None)
        flagged = replace(report, red_flag=True, red_flag_rule_id=rule_id)
        if item is not None:
            flagged = self._attach_and_exclude(user_id, flagged, item)
        self._repos.history.save_report(flagged)
        return ReactionResult(ResultKind.STOP, flagged, rule_id=rule_id)

    def _name_red_flag_product(
        self, user_id: UUID, report: ReactionReport, item_id: UUID
    ) -> ReactionResult:
        """The user says which product it was. It is stopped as well; one that was stopped on a
        guess stays stopped and excluded."""
        item = self._repos.routine.get(user_id, item_id)
        if item is None:
            raise not_found("That product")
        named = self._attach_and_exclude(user_id, report, item)
        self._repos.history.save_report(named)
        return ReactionResult(ResultKind.STOP, named, rule_id=report.red_flag_rule_id)

    def _attach_and_exclude(
        self, user_id: UUID, report: ReactionReport, item: RoutineItem
    ) -> ReactionReport:
        self._repos.history.add_exclusion(
            user_id,
            item.product_id,
            None if item.product_id else typed_key(item.typed_name),
            ExclusionReason.RED_FLAG,
            self._now,
        )
        return self._attach(user_id, report, item)

    def _attach(self, user_id: UUID, report: ReactionReport, item: RoutineItem) -> ReactionReport:
        """Links the report to the item and stops it (a second report leaves it as it is)."""
        products = products_of(self._repos, [item])
        stopped = item.status is RoutineStatus.STOPPED
        same_item = report.routine_item_id == item.id
        kept = report.earlier_status if same_item else None  # handed over by a deleted report
        earlier = kept if stopped else item.status
        if not stopped:
            self._repos.routine.stop(item, self._now)
        return replace(
            report,
            routine_item_id=item.id,
            product_id=item.product_id,
            normalised_name=typed_key(item.typed_name) if item.product_id is None else None,
            product_label=item_label(item, products),
            earlier_status=earlier,
        )

    def _apply_details(
        self, user_id: UUID, report: ReactionReport, details: PickedDetails
    ) -> ReactionResult:
        if details.strength is not None and not 1 <= details.strength <= 5:
            raise Refused(422, "strength_range", "Strength must be 1 to 5.", "Try again.")
        item = self._repos.routine.get(user_id, details.item_id) if details.item_id else None
        if details.item_id is not None and item is None:
            raise not_found("That product")
        updated = replace(
            report,
            symptoms=tuple(s.value for s in details.symptoms),
            onset=details.onset.value if details.onset else None,
            strength=details.strength,
            eased_after_washing=details.eased_after_washing,
        )
        if item is None or not details.symptoms:
            self._repos.history.save_report(updated)
            return ReactionResult(ResultKind.NEEDS_PICK, updated)
        # The label is set only by _attach: an item the AI merely named is not stopped yet.
        if updated.routine_item_id != item.id or updated.product_label is None:
            updated = self._attach(user_id, updated, item)
        self._repos.history.save_report(updated)
        return ReactionResult(ResultKind.RECORDED, updated)

    def _read(self, user_id: UUID, report: ReactionReport) -> ReactionResult:
        """One read_reaction call. Any failure leaves the message saved and asks for a pick."""
        items = [
            i
            for i in self._repos.routine.for_user(user_id)
            if i.status is not RoutineStatus.STOPPED
        ]
        products = products_of(self._repos, items)
        request = ReactionReadRequest(
            message=report.message or "",
            products=tuple((str(i.id), item_label(i, products)) for i in items),
        )

        def call() -> ReactionReadAnswer:
            return self._ai.llm.read_reaction(request)

        answer = self._ai.run_one(user_id, "read_reaction", call)
        read = self._validated(answer, [str(i.id) for i in items])
        if read is None:
            notice = "We could not read your message. Please pick below."
            return ReactionResult(ResultKind.NEEDS_PICK, report, notice=notice)
        report = replace(report, read_by="AI")
        if read.warning_signs:
            # Keep the product the message named, so that a "yes" stops the right one.
            named = UUID(read.item_id) if read.item_id else None
            waiting = replace(
                report,
                question_waiting=True,
                waiting_signs=read.warning_signs,
                routine_item_id=named,
            )
            self._repos.history.save_report(waiting)
            return ReactionResult(ResultKind.QUESTION, waiting, signs=read.warning_signs)
        if read.off_topic:
            self._repos.history.save_report(report)
            return ReactionResult(
                ResultKind.OFF_TOPIC, report, notice="I can only record reactions here."
            )
        return self._needs_or_apply(user_id, report, read)

    def _needs_or_apply(
        self, user_id: UUID, report: ReactionReport, read: ReadReaction | None
    ) -> ReactionResult:
        if read is None or read.item_id is None or not read.symptoms:
            self._repos.history.save_report(report)
            return ReactionResult(ResultKind.NEEDS_PICK, report)
        details = PickedDetails(
            item_id=UUID(read.item_id),
            symptoms=read.symptoms,
            onset=read.onset,
            strength=read.strength,
            eased_after_washing=read.eased_after_washing,
        )
        return self._apply_details(user_id, report, details)

    def _validated(
        self, answer: ReactionReadAnswer | None, routine_ids: list[str]
    ) -> ReadReaction | None:
        if answer is None:
            return None
        try:
            return check_reaction_read(
                answer.item_id,
                answer.symptoms,
                answer.warning_signs,
                answer.onset,
                answer.strength,
                answer.eased_after_washing,
                answer.off_topic,
                routine_ids,
            )
        except InvalidAiAnswer:
            return None

    def _restore(self, user_id: UUID, report: ReactionReport) -> None:
        """Undo for a report without a warning sign: the item goes back to its earlier status,
        unless another report or a warning sign keeps it stopped, or that would make a second
        patch test (then it stays STOPPED)."""
        if report.routine_item_id is None or report.earlier_status is None:
            return
        item = self._repos.routine.get(user_id, report.routine_item_id)
        if item is None or item.status is not RoutineStatus.STOPPED:
            return
        if self._has_red_flag(user_id, item):
            return
        others = [
            r
            for r in self._repos.history.reports(user_id)
            if r.id != report.id and r.routine_item_id == item.id
        ]
        if others:  # deleting the last of them brings the product back
            heir = replace(others[0], earlier_status=report.earlier_status)
            self._repos.history.save_report(heir)
            return
        if report.earlier_status is RoutineStatus.PATCH_TESTING and any(
            i.status is RoutineStatus.PATCH_TESTING for i in self._repos.routine.for_user(user_id)
        ):
            return
        self._repos.routine.save(replace(item, status=report.earlier_status, stopped_at=None))

    def _has_red_flag(self, user_id: UUID, item: RoutineItem) -> bool:
        name = None if item.product_id else typed_key(item.typed_name)
        return any(
            e.reason is ExclusionReason.RED_FLAG
            and e.product_id == item.product_id
            and e.normalised_name == name
            for e in self._repos.history.exclusions(user_id)
        )
