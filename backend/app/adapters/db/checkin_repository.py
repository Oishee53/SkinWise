from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Connection, Row, func, insert, select, update

from app.adapters.db.tables import ai_calls, routine_items
from app.adapters.db.tables import checkins as table
from app.domain.records import Checkin
from app.domain.routine_item_rules import CheckinAnswer, RoutineStatus


def _to_checkin(row: Row[Any]) -> Checkin:
    return Checkin(
        id=row.id,
        user_id=row.user_id,
        routine_item_id=row.routine_item_id,
        sequence=row.sequence,
        due_at=row.due_at,
        answered_at=row.answered_at,
        answer=CheckinAnswer(row.answer) if row.answer else None,
        details=row.details,
    )


class SqlCheckinRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, user_id: UUID, item_id: UUID, sequence: int, due_at: datetime) -> None:
        self._connection.execute(
            insert(table).values(
                id=uuid4(),
                user_id=user_id,
                routine_item_id=item_id,
                sequence=sequence,
                due_at=due_at,
            )
        )

    def get(self, user_id: UUID, checkin_id: UUID) -> Checkin | None:
        query = select(table).where(table.c.id == checkin_id, table.c.user_id == user_id)
        row = self._connection.execute(query.with_for_update()).first()
        return _to_checkin(row) if row else None

    def for_item(self, item_id: UUID) -> list[Checkin]:
        query = select(table).where(table.c.routine_item_id == item_id).order_by(table.c.sequence)
        return [_to_checkin(row) for row in self._connection.execute(query)]

    def for_user(self, user_id: UUID) -> list[Checkin]:
        query = select(table).where(table.c.user_id == user_id).order_by(table.c.due_at)
        return [_to_checkin(row) for row in self._connection.execute(query)]

    def due(self, user_id: UUID, now: datetime) -> list[Checkin]:
        """Unanswered check-ins that are due, for items still IN_USE only."""
        query = (
            select(table)
            .join(routine_items, routine_items.c.id == table.c.routine_item_id)
            .where(
                table.c.user_id == user_id,
                table.c.answered_at.is_(None),
                table.c.due_at <= now,
                routine_items.c.status == RoutineStatus.IN_USE.value,
            )
            .order_by(table.c.due_at)
        )
        return [_to_checkin(row) for row in self._connection.execute(query)]

    def answer(
        self, checkin_id: UUID, answer: CheckinAnswer, details: dict[str, Any] | None, now: datetime
    ) -> None:
        self._connection.execute(
            update(table)
            .where(table.c.id == checkin_id)
            .values(answer=answer.value, details=details, answered_at=now)
        )

    def clear_details(self, checkin_id: UUID) -> None:
        self._connection.execute(update(table).where(table.c.id == checkin_id).values(details=None))

    def next_sequence(self, item_id: UUID) -> int:
        query = select(func.coalesce(func.max(table.c.sequence), 0)).where(
            table.c.routine_item_id == item_id
        )
        return int(self._connection.execute(query).scalar_one()) + 1

    def age(self, user_id: UUID, days: int) -> None:
        shift = timedelta(days=days)
        self._connection.execute(
            update(table).where(table.c.user_id == user_id).values(due_at=table.c.due_at - shift)
        )


class SqlAiCallRepository:
    """The AI call log for the limits. Job, outcome and time only."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, user_id: UUID | None, job: str, outcome: str, now: datetime) -> None:
        self._connection.execute(
            insert(ai_calls).values(
                id=uuid4(), user_id=user_id, job=job, outcome=outcome, created_at=now
            )
        )

    def count_user_since(self, user_id: UUID, since: datetime) -> int:
        query = select(func.count()).where(
            ai_calls.c.user_id == user_id, ai_calls.c.created_at >= since
        )
        return int(self._connection.execute(query).scalar_one())

    def count_all_since(self, since: datetime) -> int:
        query = select(func.count()).where(ai_calls.c.created_at >= since)
        return int(self._connection.execute(query).scalar_one())
