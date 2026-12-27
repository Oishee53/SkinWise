"""The exam runner through the real API, with a scripted AI: nothing here calls Groq."""

import logging

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from test_agent_api import Scripted, answer, find

from app.exam.questions import QUESTIONS
from app.exam.run import run_exam
from app.services.ports import AgentRequest, AgentTurn, LlmUnavailable

pytestmark = pytest.mark.usefixtures("catalogue")


def users(app: FastAPI) -> int:
    with app.state.engine.connect() as connection:
        return int(connection.execute(text("SELECT count(*) FROM users")).scalar_one())


def limited(_: AgentRequest) -> AgentTurn:
    logging.getLogger("skinwise").warning("ai call failed (provider=x, job=agent, status=429)")
    raise LlmUnavailable("agent")


def test_when_the_limit_is_reached_it_waits_once_then_stops(app: FastAPI) -> None:
    app.state.llm = Scripted(limited, limited, limited, limited)
    waits: list[float] = []
    done, not_asked = run_exam(app, [1, 7, 13], wait=waits.append, say=lambda _: None)
    assert [o.question.number for o in done] == [1]
    assert not_asked == [7, 13]
    assert waits == [65.0]
    assert users(app) == 0


def test_it_asks_scores_and_removes_its_accounts(app: FastAPI) -> None:
    with app.state.engine.begin() as connection:  # the samples all cost more than the question
        connection.execute(text("UPDATE products SET price_bdt = 900"))
    script = Scripted(find(max_price_bdt=1000), answer("Here is one.", 1), answer("Hello."))
    app.state.llm = script
    said: list[str] = []
    done, not_asked = run_exam(app, [3, 7, 13], wait=lambda _: None, say=said.append)
    assert not_asked == []
    assert {o.question.number: o.problems for o in done} == {
        3: [],
        7: [],
        13: ["Shows that product"],
    }
    assert any("Here is one." in line for line in said)  # a person can read every answer
    assert users(app) == 0


def test_a_follow_up_gets_the_answer_before_it(app: FastAPI) -> None:
    script = Scripted(answer("First answer."), answer("There is no cheaper one."))
    app.state.llm = script
    run_exam(app, [8, 9], wait=lambda _: None, say=lambda _: None)
    lines = [line.text for line in script.seen[1].conversation]
    assert lines[0] == QUESTIONS[7].ask and lines[1].startswith("First answer.")


def test_a_crash_still_removes_the_account(app: FastAPI) -> None:
    app.state.llm = Scripted(RuntimeError("boom"))
    with pytest.raises(RuntimeError):
        run_exam(app, [7], wait=lambda _: None, say=lambda _: None)
    assert users(app) == 0
