"""The safety gate. A search, a choice or a start is allowed only through this check."""

from datetime import datetime, timedelta

from app.domain.safety_outcome import Outcome, StoredAssessment
from app.domain.safety_rules import RULES_VERSION

MAX_AGE = timedelta(hours=12)


def gate_allows(newest: StoredAssessment | None, session_hash: str, now: datetime) -> bool:
    """`newest` is the user's newest assessment across all login sessions, or None.

    Allowed only if it is a proceed, was made in this login session, is under 12 hours old and
    was made under the current rules. A stop saved later therefore overrides an earlier proceed.
    """
    return (
        newest is not None
        and newest.outcome in (Outcome.PROCEED, Outcome.PROCEED_WITH_CAUTION)
        and newest.session_hash == session_hash
        and now - newest.created_at < MAX_AGE
        and newest.rules_version == RULES_VERSION
    )
