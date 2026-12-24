"""AI call limits (doc 05): 30 an hour for a user, and a daily limit for the whole app."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.adapters.fake_llm import FakeLlm
from app.services.ai_service import USER_HOURLY_LIMIT, AiService

NOW = datetime(2026, 12, 24, 12, tzinfo=UTC)
ANA, BEN = uuid4(), uuid4()


class Calls:
    def __init__(self) -> None:
        self.rows: list[tuple[UUID | None, datetime]] = []

    def add(self, user_id: UUID | None, job: str, outcome: str, now: datetime) -> None:
        self.rows.append((user_id, now))

    def count_user_since(self, user_id: UUID, since: datetime) -> int:
        return sum(1 for user, at in self.rows if user == user_id and at >= since)

    def count_all_since(self, since: datetime) -> int:
        return sum(1 for _, at in self.rows if at >= since)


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
    results = service(calls, daily=3).run_many(ANA, "test", [lambda: "ok"] * 4)
    assert results == ["ok", "ok", "ok", None]
    assert len(calls.rows) == 3
