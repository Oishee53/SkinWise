from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Connection, delete, insert, select

from app.adapters.db.tables import sessions
from app.services.auth_service import SessionRecord


class SqlSessionRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, token_hash: str, user_id: UUID, expires_at: datetime) -> None:
        self._connection.execute(
            insert(sessions).values(
                token_hash=token_hash,
                user_id=user_id,
                expires_at=expires_at,
                created_at=datetime.now(UTC),
            )
        )

    def get(self, token_hash: str) -> SessionRecord | None:
        row = self._connection.execute(
            select(sessions.c.user_id, sessions.c.expires_at).where(
                sessions.c.token_hash == token_hash
            )
        ).first()
        return SessionRecord(user_id=row.user_id, expires_at=row.expires_at) if row else None

    def delete(self, token_hash: str) -> None:
        self._connection.execute(delete(sessions).where(sessions.c.token_hash == token_hash))

    def delete_for_user(self, user_id: UUID) -> None:
        self._connection.execute(delete(sessions).where(sessions.c.user_id == user_id))
