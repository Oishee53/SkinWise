"""Saves an earlier chat straight in the database, for tests that start in the middle of one."""

from collections.abc import Iterable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text as sql

from app.adapters.db.chat_repository import SqlChatRepository
from app.adapters.db.product_repository import SqlProductRepository
from app.adapters.db.search_repository import SqlSearchRepository
from app.domain.records import ChatTurn, Recommendation, SearchMode, SearchRun, SearchStatus
from app.domain.routine_rules import Category

Said = tuple[str, str, tuple[str, ...]]  # the question, the answer, the products shown under it


def said(text: str, *shown: str, question: str = "") -> Said:
    return question, text, shown


def asked(question: str) -> Said:
    return question, "", ()


def saved_chat(client: TestClient, turns: Iterable[Said]) -> str:
    now = datetime.now(UTC)
    email = client.get("/api/me").json()["email"]
    with client.app.state.engine.begin() as db:  # type: ignore[attr-defined]
        user_id: UUID = db.execute(
            sql("SELECT id FROM users WHERE email = :email"), {"email": email}
        ).scalar_one()
        products = SqlProductRepository(db)
        by_name = {p.display_name: p for kind in Category for p in products.in_category(kind)}
        chats = SqlChatRepository(db)
        chat = chats.start(user_id, "Earlier", now)
        for question, text, shown in turns:
            run = SearchRun(
                id=uuid4(), user_id=user_id, mode=SearchMode.REPLACE, category=None,
                replaces_item_id=None, assessment_id=uuid4(), profile_version=1,
                status=SearchStatus.DONE, failure_reason=None, ai_used=False, banners=(),
                created_at=now,
            )  # fmt: skip
            recs = [
                Recommendation(uuid4(), run.id, p.id, p.category, rank, "Fits.", False, ())
                for rank, p in enumerate((by_name[name] for name in shown), 1)
            ]
            SqlSearchRepository(db).add(run, recs)
            turn = ChatTurn(question, "answer", text, (), (run.id,))
            assert chats.add_turn(user_id, chat, turn, now)
    return str(chat)
