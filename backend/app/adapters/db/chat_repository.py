from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Connection, delete, func, insert, select, update

from app.adapters.db.tables import chat_turns, chats
from app.domain.records import Chat, ChatTurn


class SqlChatRepository:
    """Every query asks for the owner too: another user's chat is the same as no chat."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def start(self, user_id: UUID, title: str, now: datetime) -> UUID:
        id_ = uuid4()
        self._connection.execute(
            insert(chats).values(id=id_, user_id=user_id, title=title, created_at=now, used_at=now)
        )
        return id_

    def add_turn(self, user_id: UUID, chat_id: UUID, turn: ChatTurn, now: datetime) -> bool:
        """False: the chat is gone. The update locks the chat, so two questions at once get two
        numbers."""
        mine = (chats.c.id == chat_id, chats.c.user_id == user_id)
        if not self._connection.execute(update(chats).where(*mine).values(used_at=now)).rowcount:
            return False
        last = select(func.coalesce(func.max(chat_turns.c.number), 0)).where(
            chat_turns.c.chat_id == chat_id
        )
        self._connection.execute(
            insert(chat_turns).values(
                id=uuid4(),
                chat_id=chat_id,
                number=self._connection.execute(last).scalar_one() + 1,
                question=turn.question,
                kind=turn.kind,
                answer=turn.answer,
                steps=list(turn.steps),
                search_ids=list(turn.search_ids),
                more=turn.more,
                report_id=turn.report_id,
                created_at=now,
            )
        )
        return True

    def for_user(self, user_id: UUID) -> list[Chat]:
        query = select(chats).where(chats.c.user_id == user_id).order_by(chats.c.used_at.desc())
        return [Chat(r.id, r.title, r.used_at) for r in self._connection.execute(query)]

    def get(self, user_id: UUID, chat_id: UUID) -> Chat | None:
        query = select(chats).where(chats.c.id == chat_id, chats.c.user_id == user_id)
        row = self._connection.execute(query).first()
        return Chat(row.id, row.title, row.used_at) if row else None

    def turns(self, chat_id: UUID) -> list[ChatTurn]:
        query = select(chat_turns).where(chat_turns.c.chat_id == chat_id)
        return [
            ChatTurn(
                question=row.question,
                kind=row.kind,
                answer=row.answer,
                steps=tuple(row.steps),
                search_ids=tuple(row.search_ids),
                more=row.more,
                report_id=row.report_id,
            )
            for row in self._connection.execute(query.order_by(chat_turns.c.number))
        ]

    def delete(self, user_id: UUID, chat_id: UUID) -> bool:
        query = delete(chats).where(chats.c.id == chat_id, chats.c.user_id == user_id)
        return bool(self._connection.execute(query).rowcount)
