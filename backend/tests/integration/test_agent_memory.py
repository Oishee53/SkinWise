"""A follow-up question knows what the chat showed before (feature 32), with a scripted AI."""

from typing import Any

import pytest
from chats import asked, said
from fastapi import FastAPI
from test_agent_api import RETINOL, Scripted, add_own, answer, ask, call, last_result, play

pytestmark = pytest.mark.usefixtures("catalogue")

NIGHT = "Isntree Retinal Night Serum"
ACID = "Isntree Hyaluronic Acid Serum"
GEL = "Isntree Aqua Sun Gel SPF50+"
REACTED = "It is very light. A buyer reported a reaction to the smell. It has no white cast."


def look(name: str = "", **more: Any) -> Any:
    return call("check_product", {"name": name, **more})


def sent(script: Any, turn: int = 0) -> list[str]:
    return [line.text for line in script.seen[turn].conversation]


# What the AI may read of the chat


def test_the_users_own_health_words_still_never_go_to_the_ai(app: FastAPI) -> None:
    client, script = play(app, answer("Ok."))
    earlier = [said("Sure.", question="Light one please. I am pregnant.")]
    ask(client, earlier=earlier)
    assert sent(script) == ["Sure.", "Find a sunscreen"]


def test_an_answer_about_a_buyers_reaction_is_not_forgotten(app: FastAPI) -> None:
    """2026-12-30: the whole first answer was dropped, with the products it showed."""
    client, script = play(app, answer("Ok."))
    ask(client, earlier=[said(REACTED, GEL, question="Find a sunscreen")])
    line = sent(script)[1]
    assert "very light" in line and "white cast" in line and GEL in line
    assert "reaction" not in line


def test_an_answer_from_a_safety_answer_only_gives_its_products_back(app: FastAPI) -> None:
    client, script = play(app, call("check_ingredient", {"name": "retinol"}), answer("Ok."))
    text = ask(client, "is retinol suitable for me?").json()["text"]
    ask(client, earlier=[said(text[:300], GEL)])
    line = sent(script, 1)[0]
    assert GEL in line and "checks" not in line and "retinol" not in line.lower()


def test_the_ai_reads_only_the_last_four_questions_and_answers(app: FastAPI) -> None:
    client, script = play(app, answer("Ok."))
    ask(client, earlier=[said("A.", question=f"q{n}") for n in range(6)])
    assert sent(script) == ["q2", "A.", "q3", "A.", "q4", "A.", "q5", "A.", "Find a sunscreen"]


def test_a_long_answer_is_cut_but_never_its_products(app: FastAPI) -> None:
    client, script = play(app, answer("Ok."))
    ask(client, earlier=[said("Very light. " * 200, GEL)])
    line = sent(script)[0]
    assert len(line) <= 600 and line.startswith("Very light.") and GEL in line


def test_a_product_shown_long_ago_is_still_known(app: FastAPI) -> None:
    client, script = play(app, look("Isntree serum"), answer("Ok."))
    ask(client, "and that isntree serum?", earlier=[said("One.", NIGHT), *[asked("Hm?")] * 6])
    assert last_result(script.seen[1])["name"] == NIGHT


def test_the_products_keep_the_order_of_the_page(app: FastAPI) -> None:
    """So that "the first one" is the first card, not the longest name."""
    client, script = play(app, answer("Ok."))
    ask(client, earlier=[said("Two.", GEL, ACID)])
    line = sent(script)[0]
    assert line.index(GEL) < line.index(ACID)


# "This Isntree one"


@pytest.mark.parametrize("shown", [NIGHT, ACID])
def test_the_product_just_shown_wins_from_others_with_these_words(app: FastAPI, shown: str) -> None:
    client, script = play(app, look("Isntree serum"), answer("Ok."))
    ask(client, "does this isntree one feel light?", earlier=[said("One.", shown)])
    assert last_result(script.seen[1])["name"] == shown


def test_the_newest_answer_counts_first(app: FastAPI) -> None:
    client, script = play(app, look("Isntree serum"), answer("Ok."))
    ask(client, "and this one?", earlier=[said("One.", ACID), said("Another.", NIGHT)])
    assert last_result(script.seen[1])["name"] == NIGHT


def test_a_full_name_wins_from_what_was_shown(app: FastAPI) -> None:
    client, script = play(app, look(ACID), answer("Ok."))
    ask(client, "and the acid serum?", earlier=[said("One.", NIGHT)])
    assert last_result(script.seen[1])["name"] == ACID


@pytest.mark.parametrize("shown", [(), (NIGHT, ACID)])
def test_two_that_fit_are_asked_about_and_never_guessed(
    app: FastAPI, shown: tuple[str, ...]
) -> None:
    client, script = play(app, look("Isntree serum"), answer("Which Isntree serum do you mean?"))
    body = ask(client, "is the isntree serum light?", earlier=[said("Two.", *shown)]).json()
    result = last_result(script.seen[1])
    assert {p["name"] for p in result["several"]} == {NIGHT, ACID}
    assert "ask" in result["note"]
    assert (body["text"], body["searches"]) == ("Which Isntree serum do you mean?", [])


# "Does it have retinol in it?"


def test_no_is_read_from_the_whole_list(app: FastAPI) -> None:
    client, script = play(app, look("isntree sunscreen", ingredient="retinol"))
    body = ask(client, "does this isntree one have retinol?", earlier=[said("One.", GEL)]).json()
    assert f"about {GEL}" in body["text"] and "No: " in body["text"]
    assert len(script.seen) == 1  # code wrote it
    names = [r["product"]["name"] for s in body["searches"] for r in s["recommendations"]]
    assert len(names) == 1 and "Aqua Sun Gel" in names[0]


def test_the_ai_does_not_hear_what_is_in_a_product_that_did_not_pass(app: FastAPI) -> None:
    client, script = play(
        app, look("Retinol Night", ingredient="retinol"), answer("Ok."), pregnant="yes"
    )
    body = ask(client, "does the retinol night cream have retinol?").json()
    assert "Yes: " in body["text"] and "did not pass your checks" in body["text"]
    assert body["searches"] == [] and len(script.seen) == 1
    ask(client, earlier=[said(body["text"])])
    assert sent(script, 1) == ["Find a sunscreen"]


def test_a_found_product_can_be_asked_about_by_number(app: FastAPI) -> None:
    client, _ = play(
        app,
        call("find_products", {"category": "MOISTURISER"}),
        call("check_product", {"product_number": 1, "ingredient": "water"}),
    )
    add_own(client, "My serum", RETINOL)
    assert "Yes: " in ask(client, "Find a cream. Is there water in it?").json()["text"]


@pytest.mark.parametrize(
    "guess", ["No, it does not contain retinal.", "We have no information about retinal in it."]
)
def test_a_guess_from_the_main_ingredients_is_sent_back(app: FastAPI, guess: str) -> None:
    """2026-12-30: the AI said "no" after it had seen six ingredients of the list."""
    moves = (look(NIGHT), answer(guess), look(NIGHT, ingredient="retinal"))
    client, script = play(app, *moves)
    add_own(client, "My sunscreen", "Water, Zinc Oxide, Glycerin, Squalane, Panthenol",
            "SUNSCREEN", "MORNING")  # fmt: skip
    body = ask(client, "does the night serum have retinal?").json()
    assert "ingredient" in last_result(script.seen[2])["error"]
    assert "Yes: its list has Retinal" in body["text"]


def test_a_claim_about_a_product_that_did_not_pass_is_never_confirmed(app: FastAPI) -> None:
    """Right or wrong gets the same reply, so the AI cannot find out the reason (D-05)."""
    replies: list[str] = []
    for guess in ("It contains retinol.", "It does not contain retinol."):
        moves = (look("Retinol Night"), answer(guess), answer("It cannot be suggested."))
        script = Scripted(*moves)
        if not replies:
            client, script = play(app, *moves, pregnant="yes")
        app.state.llm = script
        ask(client, "Is Retinol Night good for me?")
        replies.append(last_result(script.seen[2])["error"])
    assert replies[0] == replies[1]
