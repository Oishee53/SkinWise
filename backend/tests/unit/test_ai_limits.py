"""AI call limits (doc 05): 30 an hour for a user, and a daily limit for the whole app."""

from collections import Counter
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import UUID, uuid4

from app.adapters.fake_llm import FakeLlm
from app.services.ai_service import USER_HOURLY_LIMIT, AiService

NOW = datetime(2026, 12, 24, 12, tzinfo=UTC)
ANA, BEN = uuid4(), uuid4()


class Calls:
    def __init__(self) -> None:
        self.rows: list[tuple[UUID | None, str, datetime]] = []

    def add(self, user_id: UUID | None, job: str, outcome: str, now: datetime) -> None:
        self.rows.append((user_id, job, now))

    def counts_since(self, since: datetime, user_id: UUID | None = None) -> dict[str, int]:
        wanted = [j for u, j, at in self.rows if at >= since and user_id in (None, u)]
        return dict(Counter(wanted))


def service(calls: Calls, daily: int = 1000, now: datetime = NOW) -> AiService:
    return AiService(calls, FakeLlm(), daily, now)


def test_the_31st_call_of_a_user_in_an_hour_is_not_made() -> None:
    calls = Calls()
    ai = service(calls)
    results = [ai.run_one(ANA, "test", lambda: "ok") for _ in range(31)]
    assert results == ["ok"] * 30 + [None]
    assert USER_HOURLY_LIMIT == len(calls.rows) == 30
    assert ai.run_one(BEN, "test", lambda: "ok") == "ok"
    assert service(calls, now=NOW + timedelta(hours=1, seconds=1)).allowed(ANA, 1) == 1


def test_the_daily_limit_counts_every_user_together() -> None:
    calls = Calls()
    ai = service(calls, daily=2)
    assert ai.run_one(ANA, "test", lambda: "ok") == "ok"
    assert ai.run_one(BEN, "test", lambda: "ok") == "ok"
    assert ai.run_one(BEN, "test", lambda: "ok") is None
    assert service(calls, daily=2, now=NOW + timedelta(days=1, seconds=1)).allowed(BEN, 5) == 2


def test_parallel_calls_past_the_limit_are_not_made() -> None:
    calls = Calls()
    results = service(calls, daily=3).run_many(ANA, [("test", lambda: "ok")] * 4)
    assert results == ["ok", "ok", "ok", None]
    assert len(calls.rows) == 3


def test_helpers_with_their_own_model_have_their_own_limit() -> None:
    calls = Calls()
    ai = AiService(calls, FakeLlm(), 2, NOW, own_helper_model=True)
    assert ai.run_many(ANA, [("shortlist", lambda: "ok")] * 3) == ["ok", "ok", None]
    assert ai.run_one(ANA, "compare", lambda: "ok") is None
    assert ai.run_one(ANA, "agent", lambda: "ok") == "ok"
    shared = service(calls, daily=3)
    assert shared.run_one(ANA, "agent", lambda: "ok") is None


def test_agents_with_different_jobs_work_at_the_same_time() -> None:
    both_running = Barrier(2, timeout=5)  # breaks when the calls come one after the other
    results = service(Calls()).run_many(
        ANA, [("shortlist", both_running.wait), ("compare", both_running.wait)]
    )
    assert sorted(result for result in results if result is not None) == [0, 1]
