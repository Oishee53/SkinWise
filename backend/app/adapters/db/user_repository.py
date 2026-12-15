from typing import Any
from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy import Connection, Row, delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.adapters.db.tables import users
from app.domain.age_rule import AgeBand
from app.services.auth_service import EmailTaken, User


def _to_user(row: Row[Any]) -> User:
    return User(
        id=row.id,
        email=row.email,
        password_hash=row.password_hash,
        age_band=AgeBand(row.age_band),
        created_at=row.created_at,
        failed_login_count=row.failed_login_count,
        locked_until=row.locked_until,
    )


class SqlUserRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, user: User) -> None:
        try:
            self._connection.execute(
                insert(users).values(
                    id=user.id,
                    email=user.email,
                    password_hash=user.password_hash,
                    age_band=user.age_band.value,
                    failed_login_count=user.failed_login_count,
                    locked_until=user.locked_until,
                    created_at=user.created_at,
                )
            )
        except IntegrityError as error:
            if isinstance(error.orig, UniqueViolation):
                raise EmailTaken from None
            raise

    def get_by_email_for_update(self, email: str) -> User | None:
        query = select(users).where(users.c.email == email).with_for_update()
        row = self._connection.execute(query).first()
        return _to_user(row) if row else None

    def get_by_id(self, user_id: UUID) -> User | None:
        row = self._connection.execute(select(users).where(users.c.id == user_id)).first()
        return _to_user(row) if row else None

    def save(self, user: User) -> None:
        self._connection.execute(
            update(users)
            .where(users.c.id == user.id)
            .values(failed_login_count=user.failed_login_count, locked_until=user.locked_until)
        )

    def delete(self, user_id: UUID) -> None:
        self._connection.execute(delete(users).where(users.c.id == user_id))
