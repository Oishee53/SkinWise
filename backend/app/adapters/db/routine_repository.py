from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy import Connection, Row, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.adapters.db.tables import routine_items as table
from app.domain.records import RoutineItem
from app.domain.routine_item_rules import ItemSource, RoutineStatus
from app.domain.routine_rules import Category, TimeOfDay
from app.services.ports import SecondPatchTest


def _to_item(row: Row[Any]) -> RoutineItem:
    return RoutineItem(
        id=row.id,
        user_id=row.user_id,
        source=ItemSource(row.source),
        category=Category(row.category),
        time_of_day=TimeOfDay(row.time_of_day),
        product_id=row.product_id,
        typed_name=row.typed_name,
        ingredient_names=tuple(row.ingredient_names),
        ingredients_readable=row.ingredients_readable,
        status=RoutineStatus(row.status),
        created_at=row.created_at,
        replaces_item_id=row.replaces_item_id,
        plan_id=row.plan_id,
        plan_order=row.plan_order,
        patch_started_at=row.patch_started_at,
        in_use_since=row.in_use_since,
        stopped_at=row.stopped_at,
    )


def _values(item: RoutineItem) -> dict[str, Any]:
    return {
        "user_id": item.user_id,
        "source": item.source.value,
        "category": item.category.value,
        "time_of_day": item.time_of_day.value,
        "product_id": item.product_id,
        "typed_name": item.typed_name,
        "ingredient_names": list(item.ingredient_names),
        "ingredients_readable": item.ingredients_readable,
        "status": item.status.value,
        "created_at": item.created_at,
        "replaces_item_id": item.replaces_item_id,
        "plan_id": item.plan_id,
        "plan_order": item.plan_order,
        "patch_started_at": item.patch_started_at,
        "in_use_since": item.in_use_since,
        "stopped_at": item.stopped_at,
    }


def _unique_guard(error: IntegrityError) -> None:
    if isinstance(error.orig, UniqueViolation):
        raise SecondPatchTest from None
    raise error


class SqlRoutineRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def lock_user(self, user_id: UUID) -> None:
        """Serialises changes to one user's routine until the transaction ends."""
        self._connection.execute(select(func.pg_advisory_xact_lock(func.hashtext(str(user_id)))))

    def add(self, item: RoutineItem) -> None:
        try:
            with self._connection.begin_nested():
                self._connection.execute(insert(table).values(id=item.id, **_values(item)))
        except IntegrityError as error:
            _unique_guard(error)

    def save(self, item: RoutineItem) -> None:
        try:
            with self._connection.begin_nested():
                self._connection.execute(
                    update(table).where(table.c.id == item.id).values(**_values(item))
                )
        except IntegrityError as error:
            _unique_guard(error)

    def get(self, user_id: UUID, item_id: UUID) -> RoutineItem | None:
        query = select(table).where(table.c.id == item_id, table.c.user_id == user_id)
        row = self._connection.execute(query).first()
        return _to_item(row) if row else None

    def for_user(self, user_id: UUID) -> list[RoutineItem]:
        query = select(table).where(table.c.user_id == user_id).order_by(table.c.created_at)
        return [_to_item(row) for row in self._connection.execute(query)]

    def with_status(self, user_id: UUID, statuses: Iterable[RoutineStatus]) -> list[RoutineItem]:
        values = [status.value for status in statuses]
        query = (
            select(table)
            .where(table.c.user_id == user_id, table.c.status.in_(values))
            .order_by(table.c.created_at)
        )
        return [_to_item(row) for row in self._connection.execute(query)]

    def delete(self, user_id: UUID, item_id: UUID) -> bool:
        result = self._connection.execute(
            delete(table).where(table.c.id == item_id, table.c.user_id == user_id)
        )
        return result.rowcount == 1

    def count_own(self, user_id: UUID) -> int:
        query = select(func.count()).where(
            table.c.user_id == user_id,
            table.c.source == ItemSource.OWN.value,
            table.c.status != RoutineStatus.STOPPED.value,
        )
        return int(self._connection.execute(query).scalar_one())

    def age(self, user_id: UUID, days: int) -> None:
        """Test tool only: moves this user's dates back."""
        shift = timedelta(days=days)
        self._connection.execute(
            update(table)
            .where(table.c.user_id == user_id)
            .values(
                patch_started_at=table.c.patch_started_at - shift,
                in_use_since=table.c.in_use_since - shift,
                created_at=table.c.created_at - shift,
            )
        )

    def stop(self, item: RoutineItem, now: datetime) -> RoutineItem:
        stopped = replace(item, status=RoutineStatus.STOPPED, stopped_at=now)
        self.save(stopped)
        return stopped
