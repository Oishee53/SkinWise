"""Runs the safety rules, keeps the result, and answers the gate and the pre-fill."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID, uuid4

from app.domain.safety_gate import gate_allows
from app.domain.safety_outcome import Outcome, StoredAssessment, is_stop, strongest
from app.domain.safety_rules import (
    RULES_BY_ID,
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
    def recent(self, user_id: UUID, limit: int) -> list[StoredAssessment]: ...


# Stops recorded outside the safety form (doc 05, the safety gate).
STOP_SOURCES = ("reaction", "checkin")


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
        product_reaction: Answer | None = None,
    ) -> tuple[StoredAssessment, Evaluation]:
        """Runs the rules. Nothing is saved here: the caller decides what a save failure means.

        After a stop from a reaction or a check-in, the R-DERM-07 answer is required until a
        proceed is saved (slice 6b)."""
        evaluation = evaluate(
            warning_signs,
            health,
            product_reaction=product_reaction,
            require_product_reaction=self.requires_product_reaction(user_id),
        )
        answers: dict[str, Any] = {
            "warning_signs": {sign.value: answer.value for sign, answer in warning_signs.items()}
        }
        if product_reaction is not None:
            answers["product_reaction"] = product_reaction.value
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

    def newest(self, user_id: UUID) -> StoredAssessment | None:
        return self._repository.newest(user_id)

    def record_stop(
        self,
        user_id: UUID,
        session_hash: str,
        rule_ids: tuple[str, ...],
        source: str,
        now: datetime,
    ) -> StoredAssessment:
        """Every stop is recorded as an assessment (rule ids only), so it overrides any earlier
        proceed. The caller shows the stop screen even if this save fails."""
        record = StoredAssessment(
            id=uuid4(),
            user_id=user_id,
            session_hash=session_hash,
            outcome=strongest(RULES_BY_ID[rule_id].outcome for rule_id in rule_ids),
            rule_ids=rule_ids,
            rules_version=RULES_VERSION,
            answers={"source": source},
            created_at=now,
        )
        self._repository.add(record)
        return record

    def requires_product_reaction(self, user_id: UUID) -> bool:
        """True while a stop from a reaction or a check-in is newer than every proceed."""
        for record in self._repository.recent(user_id, 50):
            if not is_stop(record.outcome):
                return False
            if record.answers.get("source") in STOP_SOURCES:
                return True
        return False

    def is_proceed(self, record: StoredAssessment | None) -> bool:
        return record is not None and record.outcome in (
            Outcome.PROCEED,
            Outcome.PROCEED_WITH_CAUTION,
        )

    def latest_answers(self, user_id: UUID, now: datetime) -> LatestAnswers:
        record = self._repository.newest_with_health(user_id)
        if record is None:
            return LatestAnswers(answered_at=None, older_than_30_days=False, health=None)
        return LatestAnswers(
            answered_at=record.created_at,
            older_than_30_days=now - record.created_at > ANSWERS_ARE_OLD_AFTER,
            health=health_from_json(record.answers["health"]),
        )
