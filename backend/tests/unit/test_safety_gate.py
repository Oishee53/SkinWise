from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.safety_gate import MAX_AGE, gate_allows
from app.domain.safety_outcome import Outcome, StoredAssessment
from app.domain.safety_rules import RULES_VERSION

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
SESSION = "hash-of-this-session"


def stored(
    outcome: Outcome = Outcome.PROCEED,
    *,
    age: timedelta = timedelta(minutes=5),
    session: str = SESSION,
    rules_version: str = RULES_VERSION,
) -> StoredAssessment:
    return StoredAssessment(
        id=uuid4(),
        user_id=uuid4(),
        session_hash=session,
        outcome=outcome,
        rule_ids=(),
        rules_version=rules_version,
        answers={},
        created_at=NOW - age,
    )


def test_no_assessment_means_no() -> None:
    assert gate_allows(None, SESSION, NOW) is False


@pytest.mark.parametrize("outcome", [Outcome.EMERGENCY, Outcome.SEE_DERMATOLOGIST])
def test_a_stop_as_the_newest_assessment_means_no(outcome: Outcome) -> None:
    assert gate_allows(stored(outcome), SESSION, NOW) is False


@pytest.mark.parametrize("outcome", [Outcome.PROCEED, Outcome.PROCEED_WITH_CAUTION])
def test_a_fresh_proceed_from_this_session_means_yes(outcome: Outcome) -> None:
    assert gate_allows(stored(outcome), SESSION, NOW) is True


def test_a_proceed_from_another_login_session_means_no() -> None:
    assert gate_allows(stored(session="another-session"), SESSION, NOW) is False


def test_11_hours_59_minutes_is_allowed() -> None:
    assessment = stored(age=timedelta(hours=11, minutes=59))

    assert gate_allows(assessment, SESSION, NOW) is True


def test_12_hours_exactly_is_refused() -> None:
    assert timedelta(hours=12) == MAX_AGE
    assert gate_allows(stored(age=timedelta(hours=12)), SESSION, NOW) is False


def test_an_assessment_made_under_older_rules_means_no() -> None:
    assert gate_allows(stored(rules_version="an-older-version"), SESSION, NOW) is False
