"""AI call limits and the one place services call the model through (doc 05, AI spend).

Per user 30 calls an hour; `AI_DAILY_CALL_LIMIT` for the whole app. When the helper agents use a
model of their own (feature 28), both limits count for each model apart. A call over a limit is not
made: the caller uses its code fallback. No prompt, answer or health data is stored or logged.
"""

import logging
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import UUID

from app.services.ports import AiCallRepository, LlmClient, LlmUnavailable

logger = logging.getLogger("skinwise")

USER_HOURLY_LIMIT = 30
SHORTLIST, COMPARE = "shortlist", "compare"
HELPER_JOBS = frozenset({SHORTLIST, COMPARE})  # the specialists, which can work side by side


class AiService:
    def __init__(
        self,
        calls: AiCallRepository,
        llm: LlmClient,
        daily_limit: int,
        now: datetime,
        *,
        own_helper_model: bool = False,
    ) -> None:
        self._calls = calls
        self.llm = llm
        self._daily_limit = daily_limit
        self._now = now
        self._own_helper_model = own_helper_model
        self.retry_after: float | None = None  # what the last failed call said, in seconds

    def allowed(self, user_id: UUID, wanted: int, job: str = "agent") -> int:
        """How many of `wanted` calls for this job the limits allow right now."""

        def used(counts: Mapping[str, int]) -> int:
            helper = job in HELPER_JOBS
            return sum(
                count
                for name, count in counts.items()
                if not self._own_helper_model or (name in HELPER_JOBS) is helper
            )

        user = used(self._calls.counts_since(self._now - timedelta(hours=1), user_id))
        app = used(self._calls.counts_since(self._now - timedelta(days=1)))
        return max(0, min(wanted, USER_HOURLY_LIMIT - user, self._daily_limit - app))

    def record(self, user_id: UUID, job: str, ok: bool) -> None:
        self._calls.add(user_id, job, "ok" if ok else "fallback", self._now)

    def run_one[R](self, user_id: UUID, job: str, call: Callable[[], R]) -> R | None:
        """One call within the limits, or None (limit reached or the call failed)."""
        if self.allowed(user_id, 1, job) < 1:
            logger.info("ai limit reached (job=%s)", job)
            return None
        result: R | None = None
        try:
            result = call()
        except LlmUnavailable as error:
            self.retry_after = error.retry_after
        self.record(user_id, job, result is not None)
        return result

    def run_many[R](
        self, user_id: UUID, calls: Sequence[tuple[str, Callable[[], R]]]
    ) -> list[R | None]:
        """Agents working at the same time: each a job name and its call. All use the same model.
        Calls past the limit are not made and give None."""
        room = self.allowed(user_id, len(calls), calls[0][0]) if calls else 0
        chosen = [call for _, call in calls[:room]]
        results: list[R | None] = []
        if chosen:
            with ThreadPoolExecutor(max_workers=len(chosen)) as pool:
                results = list(pool.map(_attempt, chosen))
        for (job, _), result in zip(calls, results, strict=False):
            self.record(user_id, job, result is not None)
        return results + [None] * (len(calls) - len(chosen))


def _attempt[R](call: Callable[[], R]) -> R | None:
    try:
        return call()
    except LlmUnavailable:
        return None
