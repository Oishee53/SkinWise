"""AI call limits and the one place services call the model through (doc 05, AI spend).

Per user 30 calls an hour; `AI_DAILY_CALL_LIMIT` for the whole app. A call over a limit is not
made: the caller uses its code fallback. No prompt, answer or health data is stored or logged.
"""

import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import UUID

from app.services.ports import AiCallRepository, LlmClient, LlmUnavailable

logger = logging.getLogger("skinwise")

USER_HOURLY_LIMIT = 30


class AiService:
    def __init__(
        self, calls: AiCallRepository, llm: LlmClient, daily_limit: int, now: datetime
    ) -> None:
        self._calls = calls
        self.llm = llm
        self._daily_limit = daily_limit
        self._now = now

    def allowed(self, user_id: UUID, wanted: int) -> int:
        """How many of `wanted` calls the limits allow right now."""
        user_left = USER_HOURLY_LIMIT - self._calls.count_user_since(
            user_id, self._now - timedelta(hours=1)
        )
        app_left = self._daily_limit - self._calls.count_all_since(self._now - timedelta(days=1))
        return max(0, min(wanted, user_left, app_left))

    def record(self, user_id: UUID, job: str, ok: bool) -> None:
        self._calls.add(user_id, job, "ok" if ok else "fallback", self._now)

    def run_one[R](self, user_id: UUID, job: str, call: Callable[[], R]) -> R | None:
        """One call within the limits, or None (limit reached or the call failed)."""
        if self.allowed(user_id, 1) < 1:
            logger.info("ai limit reached (job=%s)", job)
            return None
        result = _attempt(call)
        self.record(user_id, job, result is not None)
        return result

    def run_many[R](
        self, user_id: UUID, job: str, calls: Sequence[Callable[[], R]]
    ) -> list[R | None]:
        """Calls in parallel (D-20). Calls past the limit are not made and give None."""
        room = self.allowed(user_id, len(calls))
        chosen = list(calls[:room])
        results: list[R | None] = []
        if chosen:
            with ThreadPoolExecutor(max_workers=len(chosen)) as pool:
                results = list(pool.map(_attempt, chosen))
        for result in results:
            self.record(user_id, job, result is not None)
        return results + [None] * (len(calls) - len(chosen))


def _attempt[R](call: Callable[[], R]) -> R | None:
    try:
        return call()
    except LlmUnavailable:
        return None
