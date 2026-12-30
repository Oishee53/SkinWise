"""The answer says what passed, shows every product it names, and can show more (feature 33)."""

import json
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from test_agent_api import answer, ask, find, last_result, play
from test_agent_memory import said

from app.services.ports import AgentRequest, AgentTurn

pytestmark = pytest.mark.usefixtures("catalogue")
CLEANERS = "CLEANSER"


def cards(body: dict[str, Any]) -> list[str]:
    return [r["product"]["name"] for s in body["searches"] for r in s["recommendations"]]


# Nothing passed


def test_none_passed_is_said_by_code_with_the_cheapest_that_pass(app: FastAPI) -> None:
    """2026-12-30: "We have no information about a cleanser under 1000"."""
    client, _ = play(app, find(CLEANERS, max_price_bdt=1), answer("We have no information."))
    body = ask(client, "Find a cleanser under 1 taka").json()
    assert "information" not in body["text"]
    assert "no cleansers under 1 taka in our list" in body["text"]
    assert "cheapest that pass" in body["text"] and cards(body)


def test_none_passed_never_says_why(app: FastAPI) -> None:
    moves = (find("TARGETED", ingredient="retinal"), answer("No idea."))
    client, _ = play(app, *moves, pregnant="yes")
    words = ask(client, "Find a serum with retinal").json()["text"]
    assert "None of our serums and treatments with retinal passed your checks" in words
    assert "pregnan" not in words.lower() and "safety" not in words.lower()


def test_a_later_search_that_finds_something_counts(app: FastAPI) -> None:
    client, _ = play(app, find(CLEANERS, max_price_bdt=1), find(CLEANERS), answer("Which type?"))
    assert ask(client, "Find a cleanser").json()["text"] == "Which type?"


# Every named product has its card


def test_a_shortened_name_gets_its_card(app: FastAPI) -> None:
    """2026-12-30: three cleansers in the text and two cards."""
    long = "Low pH Foam Cleanser Sedum Hyaluron Foam 150ml"
    with app.state.engine.begin() as db:
        db.execute(
            text("UPDATE products SET name = :n WHERE name = 'Low pH Foam Cleanser'"), {"n": long}
        )

    def two(request: AgentRequest) -> AgentTurn:
        found = last_result(request)["products"]
        other = next(p for p in found if "Sedum" not in p["name"])
        return answer(f"{other['name']} and Round Lab Low pH Foam Cleanser.", other["number"])

    client, _ = play(app, find(CLEANERS), two)
    names = cards(ask(client, "Find a cleanser").json())
    assert len(names) == 2 and any("Sedum" in name for name in names)


def test_our_own_instruction_never_comes_out(app: FastAPI) -> None:
    words = "These fit you. Shown: these products are on the user's screen, in this order."
    client, _ = play(app, find(), answer(words, 1))
    assert ask(client).json()["text"] == "These fit you."


# More


def test_it_says_how_many_more_passed(app: FastAPI) -> None:
    client, script = play(app, find(), answer("Two.", 1, 2))
    body = ask(client).json()
    assert body["more"] == last_result(script.seen[1])["passed"] - 2 > 0


@pytest.mark.parametrize("moves", [(answer("Hello."),), (find(), answer("Which type?"))])
def test_without_cards_there_is_no_more(app: FastAPI, moves: tuple[AgentTurn, ...]) -> None:
    client, _ = play(app, *moves)
    assert ask(client).json()["more"] == 0


def test_two_kinds_in_one_answer_have_no_more(app: FastAPI) -> None:
    def both(request: AgentRequest) -> AgentTurn:
        firsts = [json.loads(step.result)["products"][0]["number"] for step in request.steps]
        return answer("Both.", *firsts)

    client, _ = play(app, find(CLEANERS), find(), both)
    assert ask(client, "A cleanser and a sunscreen").json()["more"] == 0


def test_more_gives_only_what_was_not_shown(app: FastAPI) -> None:
    client, script = play(app, find(), answer("Two.", 1, 2), find(more=True), answer("Next.", 1))
    first = ask(client).json()
    seen = cards(first)
    body = ask(client, "Show me more", earlier=[said("Two.", *seen)])
    assert last_result(script.seen[3])["passed"] == first["more"]
    assert not set(cards(body.json())) & set(seen)


def test_when_all_were_shown_it_says_so(app: FastAPI) -> None:
    client, _ = play(app, find(more=True), answer("Hm."))
    with app.state.engine.connect() as db:
        rows = db.execute(text("SELECT brand, name FROM products WHERE category = 'SUNSCREEN'"))
        names = [f"{brand} {name}" for brand, name in rows]
    earlier = [said("A.", *names[:4]), said("B.", *names[4:])]
    body = ask(client, "Show me more", earlier=earlier).json()
    assert "You have seen all the sunscreens that passed" in body["text"] and cards(body) == []
