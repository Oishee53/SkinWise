"""Reaction reports (slices 6b, 6c), check-ins (slice 7a) and the history screen.

None of these routes is gated: reporting a reaction or a warning sign must always work."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.deps import (
    AiServiceDep,
    AssessmentServiceDep,
    ConnectionDep,
    CurrentUser,
    ReposDep,
    session_hash_of,
    utc_now,
)
from app.api.errors import error_responses
from app.api.schemas import ItemOut
from app.domain.reaction_rules import (
    ADVICE,
    NOT_A_DIAGNOSIS,
    REACTION_SIGN_LABEL,
    REACTION_SIGN_RULE,
    Onset,
    Symptom,
)
from app.domain.records import Exclusion, ExclusionReason, ReactionReport
from app.domain.routine_item_rules import CheckinAnswer, NextStep
from app.domain.safety_outcome import Outcome
from app.domain.safety_rules import RULES_BY_ID, WHAT_TO_BRING
from app.services.checkin_service import CheckinService
from app.services.reaction_service import PickedDetails, ReactionResult, ReactionService
from app.services.routine_context import item_label, products_of

router = APIRouter(prefix="/api")
ERRORS = error_responses(401, 404, 409, 422)


class SignOut(BaseModel):
    id: str
    label: str
    emergency: bool


class ReactionFormOut(BaseModel):
    signs: list[SignOut]
    symptoms: list[Symptom]
    onsets: list[Onset]
    advice: list[str]
    not_a_diagnosis: str


@router.get("/reactions/form")
def reaction_form(user: CurrentUser) -> ReactionFormOut:
    return ReactionFormOut(
        signs=[
            SignOut(
                id=sign,
                label=REACTION_SIGN_LABEL[sign],
                emergency=RULES_BY_ID[rule].outcome is Outcome.EMERGENCY,
            )
            for sign, rule in REACTION_SIGN_RULE.items()
        ],
        symptoms=list(Symptom),
        onsets=list(Onset),
        advice=list(ADVICE),
        not_a_diagnosis=NOT_A_DIAGNOSIS,
    )


class StopOut(BaseModel):
    """What the stop screen shows: fixed text only."""

    rule_id: str
    outcome: Outcome
    message: str
    what_to_bring: list[str]


def stop_out(rule_id: str) -> StopOut:
    rule = RULES_BY_ID[rule_id]
    return StopOut(
        rule_id=rule_id,
        outcome=rule.outcome,
        message=rule.message,
        what_to_bring=list(WHAT_TO_BRING) if rule.outcome is Outcome.SEE_DERMATOLOGIST else [],
    )


class ReportOut(BaseModel):
    id: UUID
    message: str | None
    routine_item_id: UUID | None
    product_label: str | None
    symptoms: list[str]
    onset: str | None
    strength: int | None
    eased_after_washing: bool | None
    red_flag: bool
    red_flag_rule_id: str | None
    question_waiting: bool
    waiting_signs: list[SignOut]
    read_by: str
    created_at: datetime

    @classmethod
    def of(cls, report: ReactionReport) -> "ReportOut":
        return cls(
            id=report.id,
            message=report.message,
            routine_item_id=report.routine_item_id,
            product_label=report.product_label,
            symptoms=list(report.symptoms),
            onset=report.onset,
            strength=report.strength,
            eased_after_washing=report.eased_after_washing,
            red_flag=report.red_flag,
            red_flag_rule_id=report.red_flag_rule_id,
            question_waiting=report.question_waiting,
            waiting_signs=[
                SignOut(
                    id=s,
                    label=REACTION_SIGN_LABEL[s],
                    emergency=RULES_BY_ID[REACTION_SIGN_RULE[s]].outcome is Outcome.EMERGENCY,
                )
                for s in report.waiting_signs
            ],
            read_by=report.read_by,
            created_at=report.created_at,
        )


class ReactionResultOut(BaseModel):
    kind: str
    report: ReportOut | None
    stop: StopOut | None
    notice: str | None
    advice: list[str]
    not_a_diagnosis: str


def _result(result: ReactionResult) -> ReactionResultOut:
    return ReactionResultOut(
        kind=result.kind.value,
        report=ReportOut.of(result.report) if result.report else None,
        stop=stop_out(result.rule_id) if result.rule_id else None,
        notice=result.notice,
        advice=list(ADVICE),
        not_a_diagnosis=NOT_A_DIAGNOSIS,
    )


class ReactionIn(BaseModel):
    """One of: a tapped warning sign, a typed message, or the picked details."""

    warning_sign: str | None = None
    message: str | None = Field(default=None, max_length=500)
    item_id: UUID | None = None
    symptoms: list[Symptom] = Field(default_factory=list)
    onset: Onset | None = None
    strength: int | None = Field(default=None, ge=1, le=5)
    eased_after_washing: bool | None = None


def _service(
    repos: ReposDep, assessments: AssessmentServiceDep, ai: AiServiceDep
) -> ReactionService:
    return ReactionService(repos, assessments, ai, utc_now())


def _details(body: ReactionIn) -> PickedDetails:
    return PickedDetails(
        item_id=body.item_id,
        symptoms=tuple(body.symptoms),
        onset=body.onset,
        strength=body.strength,
        eased_after_washing=body.eased_after_washing,
    )


@router.post("/reactions", status_code=201, responses=ERRORS)
def report_reaction(
    body: ReactionIn,
    request: Request,
    user: CurrentUser,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    ai: AiServiceDep,
    connection: ConnectionDep,
) -> ReactionResultOut:
    service = _service(repos, assessments, ai)
    session = session_hash_of(request)
    if body.warning_sign is not None:
        result = service.report_sign(user.id, session, body.warning_sign, body.item_id)
    elif body.message is not None:
        result = service.report_message(user.id, session, body.message)
    else:
        result = service.report_picked(user.id, _details(body))
    connection.commit()
    return _result(result)


@router.get("/reactions", responses=ERRORS)
def list_reactions(
    user: CurrentUser, repos: ReposDep, assessments: AssessmentServiceDep, ai: AiServiceDep
) -> list[ReportOut]:
    return [ReportOut.of(r) for r in _service(repos, assessments, ai).reports(user.id)]


class AnswerIn(BaseModel):
    has_sign: bool


@router.post("/reactions/{report_id}/answer", responses=ERRORS)
def answer_question(
    report_id: UUID,
    body: AnswerIn,
    request: Request,
    user: CurrentUser,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    ai: AiServiceDep,
    connection: ConnectionDep,
) -> ReactionResultOut:
    result = _service(repos, assessments, ai).answer_question(
        user.id, session_hash_of(request), report_id, body.has_sign
    )
    connection.commit()
    return _result(result)


@router.patch("/reactions/{report_id}", responses=ERRORS)
def correct_reaction(
    report_id: UUID,
    body: ReactionIn,
    user: CurrentUser,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    ai: AiServiceDep,
    connection: ConnectionDep,
) -> ReactionResultOut:
    result = _service(repos, assessments, ai).correct(user.id, report_id, _details(body))
    connection.commit()
    return _result(result)


@router.delete("/reactions/{report_id}", status_code=204, responses=ERRORS)
def delete_reaction(
    report_id: UUID,
    user: CurrentUser,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    ai: AiServiceDep,
    connection: ConnectionDep,
) -> None:
    _service(repos, assessments, ai).delete(user.id, report_id)
    connection.commit()


# Check-ins


class CheckinOut(BaseModel):
    id: UUID
    item: ItemOut
    sequence: int
    due_at: datetime


@router.get("/checkins/due", responses=ERRORS)
def due_checkins(
    user: CurrentUser, repos: ReposDep, assessments: AssessmentServiceDep
) -> list[CheckinOut]:
    now = utc_now()
    return [
        CheckinOut(
            id=d.checkin.id,
            item=ItemOut.of(d.item, d.label, now),
            sequence=d.checkin.sequence,
            due_at=d.checkin.due_at,
        )
        for d in CheckinService(repos, assessments, now).due(user.id)
    ]


class CheckinIn(BaseModel):
    warning_sign: str | None = None
    answer: CheckinAnswer | None = None
    note: str | None = Field(default=None, max_length=300)


class CheckinResultOut(BaseModel):
    step: NextStep
    message: str
    stop: StopOut | None


@router.post("/checkins/{checkin_id}", responses=ERRORS)
def answer_checkin(
    checkin_id: UUID,
    body: CheckinIn,
    request: Request,
    user: CurrentUser,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    connection: ConnectionDep,
) -> CheckinResultOut:
    result = CheckinService(repos, assessments, utc_now()).answer(
        user.id, session_hash_of(request), checkin_id, body.warning_sign, body.answer, body.note
    )
    connection.commit()
    return CheckinResultOut(
        step=result.outcome.step,
        message=result.outcome.message,
        stop=stop_out(result.stop_rule_id) if result.stop_rule_id else None,
    )


@router.delete("/checkins/{checkin_id}/details", status_code=204, responses=ERRORS)
def delete_checkin_details(
    checkin_id: UUID,
    user: CurrentUser,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    connection: ConnectionDep,
) -> None:
    CheckinService(repos, assessments, utc_now()).delete_details(user.id, checkin_id)
    connection.commit()


# History


class ExclusionOut(BaseModel):
    id: UUID
    label: str
    reason: ExclusionReason
    created_at: datetime


class AnsweredCheckinOut(BaseModel):
    id: UUID
    label: str
    answer: CheckinAnswer | None
    answered_at: datetime | None
    has_details: bool


class HistoryOut(BaseModel):
    items: list[ItemOut]
    reports: list[ReportOut]
    exclusions: list[ExclusionOut]
    checkins: list[AnsweredCheckinOut]


def _exclusion_label(repos: ReposDep, exclusion: Exclusion) -> str:
    if exclusion.product_id:
        product = repos.products.get(exclusion.product_id)
        return product.display_name if product else "A product"
    return exclusion.normalised_name or "A product"


@router.get("/history", responses=ERRORS)
def history(user: CurrentUser, repos: ReposDep, assessments: AssessmentServiceDep) -> HistoryOut:
    now = utc_now()
    items = repos.routine.for_user(user.id)
    products = products_of(repos, items)
    labels = {i.id: item_label(i, products) for i in items}
    return HistoryOut(
        items=[ItemOut.of(i, labels[i.id], now) for i in items],
        reports=[ReportOut.of(r) for r in repos.history.reports(user.id)],
        exclusions=[
            ExclusionOut(
                id=e.id,
                label=_exclusion_label(repos, e),
                reason=e.reason,
                created_at=e.created_at,
            )
            for e in repos.history.exclusions(user.id)
        ],
        checkins=[
            AnsweredCheckinOut(
                id=c.id,
                label=labels.get(c.routine_item_id, "A product"),
                answer=c.answer,
                answered_at=c.answered_at,
                has_details=bool(c.details),
            )
            for c in CheckinService(repos, assessments, now).history(user.id)
        ],
    )
