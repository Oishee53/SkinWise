"""What the user names in the chat decides: every concern, the kind and the ingredient (feature 35).

2026-12-30: "suggest me a skincare product for my dry, acne prone skin" gave three times only
moisturisers, only with niacinamide, and an anti-melasma cream as the best one.
"""

from typing import Any

import pytest
from chats import asked, said
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_agent_api import answer, ask, call, find, last_result, play
from test_agent_says_what_passed import cards
from test_routine_journey import PROFILE

from app.adapters.fake_llm import FakeLlm
from app.services.ports import AgentRequest, AgentTurn, LlmUnavailable

pytestmark = pytest.mark.usefixtures("catalogue")

OWNERS = (
    "im a 23 year old straight alpha male. suggest me a skincare product for my dry, acne prone "
    "skin"
)
GEL = "Isntree Aqua Sun Gel SPF50+"
NIGHT = "Isntree Retinal Night Serum"


def dark_marks_first(client: TestClient) -> None:
    """The owner's profile: other goals than the ones named in the chat."""
    goals = {"top_goal": "uneven_dull", "other_concerns": ["dark_marks"], "acne_prone": "yes"}
    assert client.put("/api/profile", json={**PROFILE, **goals}).status_code == 200


def show_all(request: AgentRequest) -> AgentTurn:
    return answer("Here.", *(p["number"] for p in last_result(request)["products"][:3]))


def kinds(body: dict[str, Any]) -> list[str]:
    return [r["category"] for s in body["searches"] for r in s["recommendations"]]


def needs(result: dict[str, Any]) -> list[str]:
    return [line.split(":")[0] for p in result["products"] for line in p["helps"]]


# The kind


def test_a_kind_nobody_named_is_questioned_once(app: FastAPI) -> None:
    client, script = play(app, find("MOISTURISER"), find("ANY"), show_all)
    body = ask(client, OWNERS).json()
    assert "ANY" in last_result(script.seen[1])["error"]
    assert sorted(kinds(body)) == ["CLEANSER", "MOISTURISER", "TARGETED"]


def test_the_ai_may_insist_when_the_words_mean_a_kind(app: FastAPI) -> None:
    client, script = play(app, find("CLEANSER"), find("CLEANSER"), answer("Here.", 1))
    assert kinds(ask(client, "মুখ ধোয়ার জন্য কিছু দাও").json()) == ["CLEANSER"]


@pytest.mark.parametrize(
    "words", ["Find a cleanser", "something to wash my face", "an spf for acne", "a night cream"]
)
def test_a_named_kind_is_never_questioned(app: FastAPI, words: str) -> None:
    client, script = play(app, find("CLEANSER"), answer("Here.", 1))
    ask(client, words)
    assert last_result(script.seen[1])["passed"] > 0


def test_any_kind_is_refused_when_the_user_named_one(app: FastAPI) -> None:
    client, script = play(app, find("ANY"), find("CLEANSER"), answer("Here.", 1))
    assert kinds(ask(client, "a cleanser for acne").json()) == ["CLEANSER"]


def test_more_of_one_kind_stays_that_kind(app: FastAPI) -> None:
    client, script = play(app, find("SUNSCREEN", more=True), answer("Here.", 1))
    ask(client, "Show me more of these", earlier=[said("One.", GEL)])
    assert "error" not in last_result(script.seen[1])


def test_any_kind_cannot_replace_a_product(app: FastAPI) -> None:
    client, script = play(app, find("ANY", replaces=1), answer("Ok."))
    ask(client, "something for acne")
    assert "error" in last_result(script.seen[1])


def test_the_products_of_three_kinds_go_together(app: FastAPI) -> None:
    client, _ = play(app, find("ANY"), show_all)
    assert "Do not start" not in ask(client, "something for wrinkles and acne").json()["text"]


def test_any_kind_under_a_price_nothing_has(app: FastAPI) -> None:
    client, _ = play(app, find("ANY", max_price_bdt=1), answer("We have no information."))
    body = ask(client, "something for acne under 1 taka").json()
    assert "There are no products under 1 taka in our list." in body["text"]
    assert len(set(kinds(body))) == 3


def test_any_kind_cheaper_and_nothing_shown_before(app: FastAPI) -> None:
    client, script = play(app, find("ANY", cheaper=True), answer("Ok."))
    ask(client, "something cheaper for acne")
    assert "error" in last_result(script.seen[1])


def test_show_more_gives_the_next_of_each_kind(app: FastAPI) -> None:
    client, script = play(app, find("ANY"), show_all, find("ANY", more=True), show_all)
    first = ask(client, OWNERS).json()
    assert first["more"] == last_result(script.seen[1])["passed"] - 3 > 0
    second = ask(client, "Show me more of these", chat_id=first["chat_id"]).json()
    assert cards(second) and not set(cards(first)) & set(cards(second))
    assert last_result(script.seen[3])["passed"] == first["more"]


def test_a_kind_the_ai_left_out_is_shown_by_code(app: FastAPI) -> None:
    """2026-12-30, the real AI: all three kinds were found, and only the moisturiser was shown."""
    client, _ = play(app, find("ANY"), answer("This one.", 2))
    body = ask(client, OWNERS).json()
    assert body["text"].startswith("This one.") and "other kinds" in body["text"]
    assert len(set(kinds(body))) == 3


def test_the_best_one_of_all_may_be_one_product(app: FastAPI) -> None:
    client, _ = play(app, find("ANY"), answer("This one.", 2))
    body = ask(client, "what's the BEST product for me then", earlier=[asked(OWNERS)]).json()
    assert len(kinds(body)) == 1 and body["text"] == "This one."


def test_sun_protection_alone_is_a_sunscreen(app: FastAPI) -> None:
    client, _ = play(app, find("ANY", concerns=["sun_protection"]), show_all)
    assert set(kinds(ask(client, "protect my skin from UV").json())) == {"SUNSCREEN"}


# The concerns


def test_every_named_concern_counts_also_one_the_ai_left_out(app: FastAPI) -> None:
    client, script = play(app, find("TARGETED", concerns=["dryness"]), answer("Here.", 1))
    dark_marks_first(client)
    body = ask(client, "a serum for my dry, acne prone skin").json()
    found = needs(last_result(script.seen[1]))
    assert {"breakouts", "dryness"} <= set(found)
    first = body["searches"][0]["recommendations"][0]
    assert first["matches"][0]["need"] in ("breakouts", "dryness")
    assert any("for breakouts, dryness and" in step for step in body["steps"])


def test_the_concerns_stay_for_the_next_question(app: FastAPI) -> None:
    for words in ("Show me more of these", "what's the BEST product for me then"):
        client, _ = play(app, find("TARGETED", concerns=["dryness"]), answer("Here.", 1))
        before = said("Ok.", NIGHT, question="a serum for my dry, acne prone skin")
        steps = ask(client, words, earlier=[before]).json()["steps"]
        assert any("for breakouts, dryness" in step for step in steps)
        client.delete("/api/me")


def test_a_new_concern_takes_the_place_of_the_old_ones(app: FastAPI) -> None:
    client, _ = play(app, find("TARGETED"), answer("Here.", 1))
    before = said("Ok.", question="a serum for acne")
    steps = ask(client, "and a serum for wrinkles?", earlier=[before]).json()["steps"]
    assert any("for fine lines" in step for step in steps)


def test_concerns_next_to_a_health_word_are_not_used_later(app: FastAPI) -> None:
    client, script = play(app, find("TARGETED"), answer("Here.", 1))
    before = said("Ok.", question="I am pregnant and have wrinkles")
    steps = ask(client, "find a serum", earlier=[before]).json()["steps"]
    assert not any("for fine lines" in step for step in steps)


# The ingredient


def test_an_ingredient_nobody_named_is_questioned_once(app: FastAPI) -> None:
    moves = (find("TARGETED", ingredient="niacinamide"), find("TARGETED"), answer("Here.", 1))
    client, script = play(app, *moves)
    body = ask(client, "a serum for acne").json()
    assert "niacinamide" in last_result(script.seen[1])["error"]
    assert not any("with niacinamide" in step for step in body["steps"])


@pytest.mark.parametrize("words", ["a niacinamide serum", "a serum with niacinimide"])
def test_a_named_ingredient_is_not_questioned(app: FastAPI, words: str) -> None:
    client, script = play(app, find("TARGETED", ingredient="Niacinamide"), answer("Here.", 1))
    ask(client, words)
    assert last_result(script.seen[1])["passed"] > 0


def test_an_ingredient_from_an_earlier_question_still_counts(app: FastAPI) -> None:
    client, script = play(app, find(ingredient="niacinamide", more=True), answer("Here."))
    ask(client, "more", earlier=[said("Ok.", GEL, question="a sunscreen with niacinamide")])
    assert "error" not in last_result(script.seen[1])


# What the answer says, and code without the AI


def test_formulated_for_is_sent_back(app: FastAPI) -> None:
    bad = answer("All of these are formulated for dry, acne-prone skin.", 1)
    client, script = play(app, find(), bad, answer("They have niacinamide.", 1))
    assert "formulated" not in ask(client).json()["text"]
    assert "formulated for" in last_result(script.seen[2])["error"]


def test_when_the_ai_is_down_code_shows_one_of_each_kind(app: FastAPI) -> None:
    client, _ = play(app, LlmUnavailable("down"), LlmUnavailable("down"))
    FakeLlm.set_down(True)
    body = ask(client, "suggest something for my dry, acne prone skin").json()
    assert body["kind"] == "partial" and len(set(kinds(body))) == 3
    assert any("breakouts" in step and "dryness" in step for step in body["steps"])


def test_a_routine_uses_every_named_concern(app: FastAPI) -> None:
    client, _ = play(app, call("build_routine", {"concerns": ["dryness"]}))
    [search] = ask(client, "a whole routine for dry, acne prone skin").json()["searches"]
    assert any("for breakouts, dryness" in step for step in search["agent_steps"])
