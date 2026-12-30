"""Chats are saved in the account, can be opened again and go on (feature 34)."""

import logging
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_agent_api import Scripted, answer, ask, find, play
from test_routine_journey import answers, code, ready

from app.services.ports import AgentRequest, AgentTurn

pytestmark = pytest.mark.usefixtures("catalogue")
CHATS = "/api/agent/chats"


def opened(client: TestClient, chat_id: str) -> dict[str, Any]:
    response = client.get(f"{CHATS}/{chat_id}")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def rows(app: FastAPI, table: str) -> int:
    with app.state.engine.connect() as db:
        return int(db.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())


# Who may see it, and what goes wrong


def test_nothing_without_a_login(app: FastAPI) -> None:
    client = TestClient(app, headers={"Content-Type": "application/json"})
    assert client.get(CHATS).status_code == 401
    assert client.get(f"{CHATS}/{uuid4()}").status_code == 401
    assert client.delete(f"{CHATS}/{uuid4()}").status_code == 401


def test_another_users_chat_does_not_exist_for_you(app: FastAPI) -> None:
    client, script = play(app, answer("Mine."))
    chat = ask(client).json()["chat_id"]
    other = ready(app, "other@example.com")
    assert other.get(CHATS).json() == []
    for id_ in (chat, uuid4()):  # the same reply, so nobody can find out which ids exist
        for refused in (
            other.get(f"{CHATS}/{id_}"),
            other.delete(f"{CHATS}/{id_}"),
            ask(other, chat_id=str(id_)),
        ):
            assert (refused.status_code, code(refused)) == (404, "not_found")
    assert len(script.seen) == 1  # no AI call was spent
    assert len(opened(client, chat)["turns"]) == 1


def test_a_warning_sign_counts_even_in_a_chat_that_is_gone(app: FastAPI) -> None:
    client, _ = play(app)
    body = ask(client, "My lips are swollen", chat_id=str(uuid4())).json()
    assert body["kind"] == "safety_question" and body["chat_id"] is None
    assert client.get("/api/reactions").json()[0]["id"] == body["report_id"]


def test_a_chat_deleted_while_the_ai_works_still_gives_the_answer(app: FastAPI) -> None:
    client, script = play(app, answer("One."))
    chat = ask(client).json()["chat_id"]

    def deleted(_: AgentRequest) -> AgentTurn:
        assert client.delete(f"{CHATS}/{chat}").status_code == 204
        return answer("Two.")

    script.moves = [deleted]
    body = ask(client, chat_id=chat).json()
    assert (body["text"], body["chat_id"]) == ("Two.", None)
    assert rows(app, "chat_turns") == 0


def test_a_crash_saves_no_half_turn(app: FastAPI) -> None:
    client, script = play(app, RuntimeError("boom"))
    quiet = TestClient(app, raise_server_exceptions=False)
    quiet.cookies = client.cookies
    assert ask(quiet).status_code == 500
    assert rows(app, "chats") == rows(app, "chat_turns") == 0


def test_two_questions_at_once_are_both_saved(app: FastAPI) -> None:
    client, script = play(app, answer("One."))
    chat = ask(client, "first").json()["chat_id"]
    both = Barrier(2, timeout=20)

    def together(_: AgentRequest) -> AgentTurn:
        both.wait()
        return answer("Ok.")

    app.state.llm = Scripted(together, together)
    with ThreadPoolExecutor(2) as pool:
        done = list(pool.map(lambda q: ask(client, q, chat_id=chat).status_code, ("a?", "b?")))
    assert done == [200, 200]
    questions = [turn["question"] for turn in opened(client, chat)["turns"]]
    assert questions[0] == "first" and sorted(questions[1:]) == ["a?", "b?"]


def test_no_chat_text_in_the_logs(app: FastAPI, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    client, _ = play(app, answer("A secret answer."))
    opened(client, ask(client, "a secret question").json()["chat_id"])
    assert "secret" not in caplog.text


# Safety


def test_a_health_line_is_saved_but_never_reaches_the_ai(app: FastAPI) -> None:
    client, script = play(app, answer("Ok."))
    chat = ask(client, "I am pregnant").json()["chat_id"]
    ask(client, chat_id=chat)
    assert opened(client, chat)["turns"][0]["question"] == "I am pregnant"
    assert [line.text for line in script.seen[0].conversation] == ["Find a sunscreen"]


def test_an_old_card_is_marked_and_cannot_be_chosen(app: FastAPI) -> None:
    client, _ = play(app, find(), answer("One.", 1))
    chat = ask(client).json()["chat_id"]
    client.post("/api/safety/assessments", json=answers(pregnant="yes"))
    [search] = opened(client, chat)["turns"][0]["reply"]["searches"]
    assert search["expired"] is True
    body = {"recommendation_id": search["recommendations"][0]["id"]}
    assert code(client.post("/api/routine-items/choose", json=body)) == "search_expired"


def test_deleting_a_chat_keeps_the_reaction_report(app: FastAPI) -> None:
    client, _ = play(app)
    chat = ask(client, "My lips are swollen").json()["chat_id"]
    assert client.delete(f"{CHATS}/{chat}").status_code == 204
    assert client.get(CHATS).json() == [] and rows(app, "chat_turns") == 0
    assert client.get("/api/reactions").json()[0]["question_waiting"] is True


def test_deleting_the_account_deletes_its_chats_only(app: FastAPI) -> None:
    client, script = play(app, answer("One."), answer("Two."))
    ask(client)
    other = ready(app, "other@example.com")
    ask(other)
    assert client.delete("/api/me").status_code == 204
    assert rows(app, "chats") == rows(app, "chat_turns") == 1
    assert len(other.get(CHATS).json()) == 1


# It works


def test_a_chat_opens_again_just_as_it_was(app: FastAPI) -> None:
    client, _ = play(app, find(), answer("Two.", 1, 2), answer("Bye."))
    first = ask(client, "  Find a   sunscreen ").json()
    second = ask(client, "thanks", chat_id=first["chat_id"]).json()
    chat = opened(client, first["chat_id"])
    assert chat["title"] == "Find a sunscreen"
    assert [turn["question"] for turn in chat["turns"]] == ["Find a sunscreen", "thanks"]
    assert [turn["reply"] for turn in chat["turns"]] == [first, second]
    assert first["more"] > 0 and first["steps"]


def test_cards_of_two_kinds_keep_their_order(app: FastAPI) -> None:
    client, _ = play(app, find("TARGETED"), find("CLEANSER"), answer("Both.", 1, 6))
    first = ask(client, "A serum and a cleanser").json()
    assert opened(client, first["chat_id"])["turns"][0]["reply"] == first


def test_the_chat_last_used_is_on_top_and_a_long_title_is_cut(app: FastAPI) -> None:
    client, _ = play(app, *[answer("Ok.")] * 3)
    old = ask(client, "The old one").json()["chat_id"]
    new = ask(client, "word " * 60).json()["chat_id"]
    assert [chat["id"] for chat in client.get(CHATS).json()] == [new, old]
    ask(client, chat_id=old)
    listed = client.get(CHATS).json()
    assert [chat["id"] for chat in listed] == [old, new]
    assert listed[0]["title"] == "The old one" and len(listed[1]["title"]) <= 80
