"""Exclusions and reaction reports: what keeps a product from being suggested again."""

from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Connection, Row, delete, insert, select, update

from app.adapters.db.tables import product_exclusions as ex_table
from app.adapters.db.tables import reaction_reports as table
from app.domain.records import Exclusion, ExclusionReason, ReactionReport
from app.domain.routine_item_rules import RoutineStatus


def _to_report(row: Row[Any]) -> ReactionReport:
    return ReactionReport(
        id=row.id,
        user_id=row.user_id,
        message=row.message,
        routine_item_id=row.routine_item_id,
        product_id=row.product_id,
        normalised_name=row.normalised_name,
        product_label=row.product_label,
        earlier_status=RoutineStatus(row.earlier_status) if row.earlier_status else None,
        symptoms=tuple(row.symptoms),
        onset=row.onset,
        strength=row.strength,
        eased_after_washing=row.eased_after_washing,
        red_flag=row.red_flag,
        red_flag_rule_id=row.red_flag_rule_id,
        question_waiting=row.question_waiting,
        waiting_signs=tuple(row.waiting_signs),
        read_by=row.read_by,
        created_at=row.created_at,
    )


def _report_values(report: ReactionReport) -> dict[str, Any]:
    return {
        "user_id": report.user_id,
        "message": report.message,
        "routine_item_id": report.routine_item_id,
        "product_id": report.product_id,
        "normalised_name": report.normalised_name,
        "product_label": report.product_label,
        "earlier_status": report.earlier_status.value if report.earlier_status else None,
        "symptoms": list(report.symptoms),
        "onset": report.onset,
        "strength": report.strength,
        "eased_after_washing": report.eased_after_washing,
        "red_flag": report.red_flag,
        "red_flag_rule_id": report.red_flag_rule_id,
        "question_waiting": report.question_waiting,
        "waiting_signs": list(report.waiting_signs),
        "read_by": report.read_by,
        "created_at": report.created_at,
    }


class SqlHistoryRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    # Exclusions

    def exclusions(self, user_id: UUID) -> list[Exclusion]:
        rows = self._connection.execute(select(ex_table).where(ex_table.c.user_id == user_id))
        return [
            Exclusion(
                id=row.id,
                user_id=row.user_id,
                product_id=row.product_id,
                normalised_name=row.normalised_name,
                reason=ExclusionReason(row.reason),
                created_at=row.created_at,
            )
            for row in rows
        ]

    def add_exclusion(
        self,
        user_id: UUID,
        product_id: UUID | None,
        normalised_name: str | None,
        reason: ExclusionReason,
        now: datetime,
    ) -> bool:
        """Stored once per product or name. False when it was already there. A warning sign
        replaces an older, weaker reason, so that it can never be undone by accident."""
        for existing in self.exclusions(user_id):
            same_product = product_id is not None and existing.product_id == product_id
            same_name = normalised_name is not None and existing.normalised_name == normalised_name
            if same_product or (product_id is None and same_name):
                if reason is ExclusionReason.RED_FLAG and existing.reason is not reason:
                    self._connection.execute(
                        update(ex_table)
                        .where(ex_table.c.id == existing.id)
                        .values(reason=reason.value)
                    )
                return False
        self._connection.execute(
            insert(ex_table).values(
                id=uuid4(),
                user_id=user_id,
                product_id=product_id,
                normalised_name=normalised_name,
                reason=reason.value,
                created_at=now,
            )
        )
        return True

    # Reaction reports

    def add_report(self, report: ReactionReport) -> None:
        self._connection.execute(insert(table).values(id=report.id, **_report_values(report)))

    def save_report(self, report: ReactionReport) -> None:
        self._connection.execute(
            update(table).where(table.c.id == report.id).values(**_report_values(report))
        )

    def report(self, user_id: UUID, report_id: UUID) -> ReactionReport | None:
        query = select(table).where(table.c.id == report_id, table.c.user_id == user_id)
        row = self._connection.execute(query).first()
        return _to_report(row) if row else None

    def reports(self, user_id: UUID) -> list[ReactionReport]:
        query = select(table).where(table.c.user_id == user_id).order_by(table.c.created_at.desc())
        return [_to_report(row) for row in self._connection.execute(query)]

    def delete_report(self, user_id: UUID, report_id: UUID) -> None:
        self._connection.execute(
            delete(table).where(table.c.id == report_id, table.c.user_id == user_id)
        )

    def has_waiting_question(self, user_id: UUID) -> bool:
        query = select(table.c.id).where(table.c.user_id == user_id, table.c.question_waiting)
        return self._connection.execute(query.limit(1)).first() is not None

    def age(self, user_id: UUID, days: int) -> None:
        shift = timedelta(days=days)
        self._connection.execute(
            update(table)
            .where(table.c.user_id == user_id)
            .values(created_at=table.c.created_at - shift)
        )
