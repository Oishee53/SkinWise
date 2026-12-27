from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Row, func, insert, select, update

from app.adapters.db.tables import safety_assessments as table
from app.domain.safety_outcome import Outcome, StoredAssessment


def _to_record(row: Row[Any]) -> StoredAssessment:
    return StoredAssessment(
        id=row.id,
        user_id=row.user_id,
        session_hash=row.session_hash,
        outcome=Outcome(row.outcome),
        rule_ids=tuple(row.rule_ids),
        rules_version=row.rules_version,
        answers=row.answers,
        created_at=row.created_at,
    )


class SqlAssessmentRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, record: StoredAssessment) -> None:
        """Always saved as the newest one. The clock can jump back (seen in Docker on Windows),
        and then a stop would look older than an earlier proceed and leave the gate open."""
        after_the_last = (
            select(func.max(table.c.created_at) + timedelta(microseconds=1))
            .where(table.c.user_id == record.user_id)
            .scalar_subquery()
        )
        self._connection.execute(
            insert(table).values(
                id=record.id,
                user_id=record.user_id,
                session_hash=record.session_hash,
                outcome=record.outcome.value,
                rule_ids=list(record.rule_ids),
                rules_version=record.rules_version,
                answers=record.answers,
                created_at=func.greatest(record.created_at, after_the_last),
            )
        )

    def newest(self, user_id: UUID) -> StoredAssessment | None:
        """The user's newest assessment in any login session."""
        query = (
            select(table)
            .where(table.c.user_id == user_id)
            .order_by(table.c.created_at.desc())
            .limit(1)
        )
        row = self._connection.execute(query).first()
        return _to_record(row) if row else None

    def newest_with_health(self, user_id: UUID) -> StoredAssessment | None:
        """The newest assessment that has health answers (a partial stop has none)."""
        query = (
            select(table)
            .where(table.c.user_id == user_id, table.c.answers.has_key("health"))
            .order_by(table.c.created_at.desc())
            .limit(1)
        )
        row = self._connection.execute(query).first()
        return _to_record(row) if row else None

    def recent(self, user_id: UUID, limit: int) -> list[StoredAssessment]:
        query = (
            select(table)
            .where(table.c.user_id == user_id)
            .order_by(table.c.created_at.desc())
            .limit(limit)
        )
        return [_to_record(row) for row in self._connection.execute(query)]

    def age(self, user_id: UUID, days: int) -> None:
        """Test tool only: moves this user's assessment dates back."""
        self._connection.execute(
            update(table)
            .where(table.c.user_id == user_id)
            .values(created_at=table.c.created_at - timedelta(days=days))
        )
