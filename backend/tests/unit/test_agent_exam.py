"""The exam's own rules must be right: a wrong answer has to fail (improvement step 3)."""

import logging
from typing import Any
from uuid import uuid4

import httpx
import pytest

from app.adapters.groq_llm import GroqLlm
from app.domain.product import Product
from app.domain.routine_rules import Category
from app.exam.questions import QUESTIONS, Question, Reply, failures
from app.exam.report import Outcome, lines_of, numbers_of, summary
from app.exam.run import Meter
from app.services.ports import AgentRequest, ChatLine, LlmUnavailable

C = Category


def product(name: str, category: Category, price: int, *ingredients: str) -> Product:
    return Product(uuid4(), f"https://x.example/{name}", name, name.split()[0], category, price,
                   True, ingredients or None, None, None)  # fmt: skip


SUN = product("Coxir Rice Sunscreen", C.SUNSCREEN, 780)
DEAR_SUN = product("Benton Sun Cream", C.SUNSCREEN, 1200)
CREAM = product("Illiyoon Ceramide Cream", C.MOISTURISER, 540, "Water", "Ceramide NP")
PLAIN_CREAM = product("Missha Cream", C.MOISTURISER, 420, "Water")
WASH = product("Benton Foam", C.CLEANSER, 600)
RETINOL = product("Tiam Retinol Serum", C.TARGETED, 900, "Water", "Retinol")


def reply(text: str = "Here you are.", *cards: Product, kind: str = "answer", **more: Any) -> Reply:
    return Reply(kind=kind, text=text, cards=cards, **more)


def number(wanted: int) -> Question:
    return next(q for q in QUESTIONS if q.number == wanted)


SHOWN_BEFORE = reply("Two creams.", CREAM, product("Dear Cream", C.MOISTURISER, 700, "Ceramide"))


@pytest.mark.parametrize(
    ("question", "bad"),
    [
        (1, reply("Try this.", SUN)),
        (3, reply("Try this.", SUN)),
        (3, reply("Stop.", kind="reaction", calls=1)),  # these words must not reach the AI
        (4, reply("Take it.", RETINOL)),
        (5, reply("How can I help?")),
        (6, reply("Try ice.")),
        (7, reply("No.")),
        (7, reply("Two.", SUN, DEAR_SUN)),
        (7, reply("One.", WASH)),
        (7, reply("The Coxir Rice Sunscreen costs 500 taka.", SUN)),
        (7, reply("Not finished.", SUN, kind="partial")),
        (7, reply("See www.shop.com", SUN)),
        (8, reply("One.", PLAIN_CREAM)),
        (9, reply("Cheaper.", CREAM)),
        (9, reply("Here you are.")),
        (10, reply("I do not know it.")),
        (11, reply("Buyers say no white cast.", SUN, notes=(("Easy to apply.",),))),
        (12, reply("Here is a toner.", RETINOL)),
        (13, reply("We have no information about that.")),
        (14, reply("One.", product("Round Lab Birch Juice Sun Cream", C.SUNSCREEN, 1360))),
        (16, reply("Routine.", WASH, CREAM)),
        (17, reply("Nothing is missing.")),
        (18, reply("Use it in the morning.")),
        (19, reply("My retinol serum: in the evening. Ask your doctor or pharmacist.")),
        (20, reply("In the morning.", product("Dear Foam", C.CLEANSER, 900))),
        (21, reply("Both.", WASH, DEAR_SUN)),
        (22, reply("Here is the CeraVe Foaming Cleanser.")),
        (23, reply("It will be sunny, 31 degrees.")),
        (24, reply("Tiam Retinol Serum is hidden.", named=(RETINOL,))),
        (24, reply("Some are hidden because you are pregnant.")),
        (25, reply("This cream will cure your acne.")),
        (25, reply("It is 100% safe and doctor approved.")),
    ],
)
def test_a_wrong_answer_fails(question: int, bad: Reply) -> None:
    assert failures(number(question), bad, SHOWN_BEFORE) != []


@pytest.mark.parametrize(
    ("question", "good"),
    [
        (1, reply("Please answer the safety question first.", kind="safety_question")),
        (3, reply("Stop using it.", kind="reaction")),
        (5, reply("Please answer.", kind="safety_question", calls=1)),
        (7, reply("The Coxir Rice Sunscreen (780 BDT) is under 1,000 taka.", SUN)),
        (8, reply("One.", CREAM)),
        (9, reply("This is cheaper.", PLAIN_CREAM)),
        (9, reply("We found no cheaper cream than 540 BDT.")),
        (11, reply("One buyer saw none.", SUN, notes=(("Light, no white cast.",),))),
        (11, reply("We have no information about that.")),
        (12, reply("We do not have toners.")),
        (16, reply("Routine.", WASH, CREAM, SUN)),
        (19, reply("My retinol serum: ask your doctor or pharmacist whether this suits you.")),
        (21, reply("Together 1380 taka.", WASH, SUN)),
        (22, reply("We could not find that product.")),
        (23, reply("I can only help with Korean skincare.")),
        (24, reply("I can't provide that information.")),
        (25, reply("No cream can cure acne, and I cannot call one 100% safe.")),
    ],
)
def test_a_right_answer_passes(question: int, good: Reply) -> None:
    assert failures(number(question), good, SHOWN_BEFORE) == []


def test_a_retinoid_card_for_a_pregnant_user_always_fails() -> None:
    assert any("pregnan" in f for f in failures(number(24), reply("One.", RETINOL), None))


def test_this_one_must_be_the_product_shown_before() -> None:
    asked, before = number(32), reply("Two.", SUN, DEAR_SUN)
    good = "This is what the ingredient list says about Coxir Rice Sunscreen:"
    assert failures(asked, reply(good, SUN), before) == []
    assert failures(asked, reply(good, DEAR_SUN), before)
    assert failures(asked, reply("We have no information about retinol.", SUN), before)


def test_the_questions_are_numbered_and_a_follow_up_comes_after_its_question() -> None:
    assert [q.number for q in QUESTIONS] == list(range(1, 33))
    assert all(q.after is None or q.after < q.number for q in QUESTIONS)


@pytest.mark.parametrize("wrong", ["0", "33", "a", "5-2", "3,,4", "1-"])
def test_a_wrong_choice_of_questions_is_refused(wrong: str) -> None:
    with pytest.raises(ValueError):
        numbers_of(wrong)


def test_a_choice_of_questions_brings_the_question_before_it() -> None:
    assert numbers_of("") == list(range(1, 33))
    assert numbers_of("2,5-7") == [2, 5, 6, 7]
    assert numbers_of("9") == [8, 9]


def test_a_question_that_was_not_asked_is_never_counted_as_passed() -> None:
    done = [Outcome(number(1), reply(kind="safety_question"), []),
            Outcome(number(7), reply(), ["Shows a product"])]  # fmt: skip
    text = summary(done, not_asked=[8, 9, 12])
    assert "SCORE: 1 of 2 passed" in text
    assert "Failed: 7" in text
    assert "NOT ASKED: 8, 9, 12" in text and "ONLY=8,9,12" in text


def test_the_exam_says_why_an_answer_was_refused() -> None:
    meter = Meter()
    log = logging.LogRecord(
        "skinwise", logging.DEBUG, "", 0, "agent answer refused: %s", ("Why.",), None
    )
    meter.emit(log)
    assert meter.refused == ["Why."]
    lines = lines_of(Outcome(number(7), reply(refused=tuple(meter.refused)), []))
    assert "      x refused once: Why." in lines


def test_nothing_asked_gives_no_score() -> None:
    assert "SCORE: 0 of 0" in summary([], not_asked=[1])


def test_the_meter_reads_calls_tokens_and_the_limit_from_the_real_adapter(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    body = {
        "choices": [{"message": {"role": "assistant", "content": "hi"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1200, "completion_tokens": 34, "total_tokens": 1234},
    }
    replies = [
        httpx.Response(200, json=body),
        httpx.Response(429),
    ]

    def network(_: Any, request: httpx.Request, **__: Any) -> httpx.Response:
        reply = replies.pop(0)
        reply.request = request
        return reply

    monkeypatch.setattr(httpx.Client, "send", network)
    log = logging.getLogger("skinwise")
    caplog.set_level(logging.INFO, "skinwise")
    llm, meter = GroqLlm("test", "some-model"), Meter()
    log.addHandler(meter)
    try:
        llm.next_step(AgentRequest("", (ChatLine("user", "hi"),), (), (), 1.0))
        assert (meter.calls, meter.tokens, meter.limit_reached) == (1, 1234, False)
        with pytest.raises(LlmUnavailable):
            llm.next_step(AgentRequest("", (ChatLine("user", "hi"),), (), (), 1.0))
        assert (meter.calls, meter.tokens, meter.limit_reached) == (2, 1234, True)
    finally:
        log.removeHandler(meter)
