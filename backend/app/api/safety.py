"""POST /api/safety/assessments and GET /api/safety/answers/latest."""

import logging
from contextlib import suppress
from datetime import datetime
from typing import Self

from fastapi import APIRouter, Request
from pydantic import BaseModel, model_validator
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import (
    AssessmentServiceDep,
    ConnectionDep,
    CurrentUser,
    session_hash_of,
    utc_now,
)
from app.api.errors import AppError, ErrorBody
from app.domain.safety_outcome import Exclusions, Outcome, is_stop
from app.domain.safety_rules import (
    RULES_BY_ID,
    WHAT_TO_BRING,
    Answer,
    Condition,
    ConditionsAnswer,
    HealthAnswers,
    MissingAnswers,
    SkipNotAllowed,
    WarningSign,
)
from app.services.assessment_service import health_to_json

router = APIRouter(prefix="/api/safety")
logger = logging.getLogger("skinwise")


class ConditionsBody(BaseModel):
    selected: list[Condition]
    skipped: bool

    @model_validator(mode="after")
    def not_both(self) -> Self:
        if self.skipped and self.selected:
            raise ValueError("a skipped answer cannot also select conditions")
        return self


class HealthBody(BaseModel):
    pregnant: Answer
    prescription: Answer
    isotretinoin_now: Answer
    isotretinoin_finished: Answer
    procedure: Answer
    conditions: ConditionsBody

    def to_domain(self) -> HealthAnswers:
        return HealthAnswers(
            pregnant=self.pregnant,
            prescription=self.prescription,
            isotretinoin_now=self.isotretinoin_now,
            isotretinoin_finished=self.isotretinoin_finished,
            procedure=self.procedure,
            conditions=ConditionsAnswer(
                selected=frozenset(self.conditions.selected), skipped=self.conditions.skipped
            ),
        )


class AssessmentRequest(BaseModel):
    # May be partial: a "yes" is a stop even if the rest was not sent.
    warning_signs: dict[WarningSign, Answer]
    health: HealthBody | None = None
    # R-DERM-07: required after a stop from a reaction or a check-in, until a proceed.
    product_reaction: Answer | None = None


class Finding(BaseModel):
    rule_id: str
    message: str


class ExclusionsBody(BaseModel):
    excluded_tags: list[str]
    no_targeted_actives: bool
    prefer_mineral_sunscreen: bool
    prefer_pregnancy_preferred: bool
    notes: list[str]

    @classmethod
    def of(cls, exclusions: Exclusions) -> "ExclusionsBody":
        return cls(
            excluded_tags=sorted(tag.value for tag in exclusions.excluded_tags),
            no_targeted_actives=exclusions.no_targeted_actives,
            prefer_mineral_sunscreen=exclusions.prefer_mineral_sunscreen,
            prefer_pregnancy_preferred=exclusions.prefer_pregnancy_preferred,
            notes=list(exclusions.notes),
        )


class AssessmentResponse(BaseModel):
    outcome: Outcome
    saved: bool
    rules_version: str
    findings: list[Finding]
    what_to_bring: list[str]
    exclusions: ExclusionsBody


class LatestAnswersResponse(BaseModel):
    answered_at: datetime | None
    older_than_30_days: bool
    health: HealthBody | None


def unavailable() -> AppError:
    return AppError(
        503,
        "safety_check_unavailable",
        "We cannot check safety right now.",
        "If you have swelling of the face or lips, trouble breathing or an eye injury, go to "
        "the nearest hospital emergency department now.",
    )


@router.post(
    "/assessments",
    responses={code: {"model": ErrorBody} for code in (401, 422, 503)},
)
def create_assessment(
    body: AssessmentRequest,
    request: Request,
    user: CurrentUser,
    connection: ConnectionDep,
    service: AssessmentServiceDep,
) -> AssessmentResponse:
    health = body.health.to_domain() if body.health else None
    try:
        record, evaluation = service.assess(
            user.id,
            session_hash_of(request),
            body.warning_signs,
            health,
            utc_now(),
            product_reaction=body.product_reaction,
        )
    except MissingAnswers:
        raise AppError(
            422,
            "answers_missing",
            "Some answers are missing.",
            "Answer every question and try again.",
        ) from None
    except SkipNotAllowed:
        raise AppError(
            422,
            "skip_not_allowed",
            "The warning signs, the reaction question and taking isotretinoin now cannot be "
            "skipped.",
            "Answer Yes or No.",
        ) from None

    saved = True
    try:
        service.save(record)
        connection.commit()
    except SQLAlchemyError as error:
        # The error text can repeat the answers, so only its type is logged.
        logger.error("could not save a safety check (%s)", type(error).__name__)
        saved = False
        with suppress(SQLAlchemyError):  # the connection may be dead; the request ends here
            connection.rollback()
    if not saved and not is_stop(record.outcome):
        raise unavailable()  # a proceed must be saved, or the gate cannot let the user on

    return AssessmentResponse(
        outcome=record.outcome,
        saved=saved,
        rules_version=record.rules_version,
        findings=[
            Finding(rule_id=rule_id, message=RULES_BY_ID[rule_id].message)
            for rule_id in evaluation.rule_ids
        ],
        what_to_bring=list(WHAT_TO_BRING) if record.outcome is Outcome.SEE_DERMATOLOGIST else [],
        exclusions=ExclusionsBody.of(evaluation.exclusions),
    )


class SafetyFormResponse(BaseModel):
    product_reaction_required: bool


@router.get("/form", responses={401: {"model": ErrorBody}})
def safety_form(user: CurrentUser, service: AssessmentServiceDep) -> SafetyFormResponse:
    """Which extra questions the form shows for this user."""
    return SafetyFormResponse(product_reaction_required=service.requires_product_reaction(user.id))


@router.get("/answers/latest", responses={401: {"model": ErrorBody}})
def latest_answers(user: CurrentUser, service: AssessmentServiceDep) -> LatestAnswersResponse:
    """The health answers of the last check, to pre-fill the form. Never the warning signs."""
    latest = service.latest_answers(user.id, utc_now())
    return LatestAnswersResponse(
        answered_at=latest.answered_at,
        older_than_30_days=latest.older_than_30_days,
        health=HealthBody.model_validate(health_to_json(latest.health)) if latest.health else None,
    )
