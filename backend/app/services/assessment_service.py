"""Runs the safety rules, keeps the result, and answers the gate and the pre-fill."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID, uuid4

from app.domain.safety_gate import gate_allows
from app.domain.safety_outcome import StoredAssessment
from app.domain.safety_rules import (
    RULES_VERSION,
    Answer,
    Condition,
    ConditionsAnswer,
    Evaluation,
    HealthAnswers,
    WarningSign,
    evaluate,
)

ANSWERS_ARE_OLD_AFTER = timedelta(days=30)


class AssessmentRepository(Protocol):
    def add(self, record: StoredAssessment) -> None: ...
    def newest(self, user_id: UUID) -> StoredAssessment | None: ...
    def newest_with_health(self, user_id: UUID) -> StoredAssessment | None: ...


@dataclass(frozen=True)
class LatestAnswers:
    """What pre-fills the form. Never the warning signs: those are asked fresh every time."""

    answered_at: datetime | None
    older_than_30_days: bool
    health: HealthAnswers | None


def health_to_json(health: HealthAnswers) -> dict[str, Any]:
    return {
        "pregnant": health.pregnant.value,
        "prescription": health.prescription.value,
        "isotretinoin_now": health.isotretinoin_now.value,
        "isotretinoin_finished": health.isotretinoin_finished.value,
        "procedure": health.procedure.value,
        "conditions": {
            "selected": sorted(condition.value for condition in health.conditions.selected),
            "skipped": health.conditions.skipped,
        },
    }


def health_from_json(data: Mapping[str, Any]) -> HealthAnswers:
    conditions = data["conditions"]
    return HealthAnswers(
        pregnant=Answer(data["pregnant"]),
        prescription=Answer(data["prescription"]),
        isotretinoin_now=Answer(data["isotretinoin_now"]),
        isotretinoin_finished=Answer(data["isotretinoin_finished"]),
        procedure=Answer(data["procedure"]),
        conditions=ConditionsAnswer(
            selected=frozenset(Condition(item) for item in conditions["selected"]),
            skipped=bool(conditions["skipped"]),
        ),
    )


class AssessmentService:
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def assess(
        self,
        user_id: UUID,
        session_hash: str,
        warning_signs: Mapping[WarningSign, Answer],
        health: HealthAnswers | None,
        now: datetime,
    ) -> tuple[StoredAssessment, Evaluation]:
        """Runs the rules. Nothing is saved here: the caller decides what a save failure means."""
        evaluation = evaluate(warning_signs, health)
        answers: dict[str, Any] = {
            "warning_signs": {sign.value: answer.value for sign, answer in warning_signs.items()}
        }
        if health is not None:
            answers["health"] = health_to_json(health)
        record = StoredAssessment(
            id=uuid4(),
            user_id=user_id,
            session_hash=session_hash,
            outcome=evaluation.outcome,
            rule_ids=evaluation.rule_ids,
            rules_version=RULES_VERSION,
            answers=answers,
            created_at=now,
        )
        return record, evaluation

    def save(self, record: StoredAssessment) -> None:
        self._repository.add(record)

    def gate_allows(self, user_id: UUID, session_hash: str, now: datetime) -> bool:
        return gate_allows(self._repository.newest(user_id), session_hash, now)

    def latest_answers(self, user_id: UUID, now: datetime) -> LatestAnswers:
        record = self._repository.newest_with_health(user_id)
        if record is None:
            return LatestAnswers(answered_at=None, older_than_30_days=False, health=None)
        return LatestAnswers(
            answered_at=record.created_at,
            older_than_30_days=now - record.created_at > ANSWERS_ARE_OLD_AFTER,
            health=health_from_json(record.answers["health"]),
        )
