"""Asks the exam questions through the app's own API, like the page does. Every question gets a new
test account, which is removed right after it."""

import logging
import re
import time
import uuid
from collections.abc import Callable, Sequence
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.adapters.db.product_repository import SqlProductRepository
from app.domain.product_search import names_in
from app.domain.routine_rules import Category
from app.domain.safety_rules import WarningSign
from app.exam.questions import QUESTIONS, Question, Reply, failures
from app.exam.report import Outcome, lines_of

TOKENS_A_MINUTE = 8000  # Groq's free plan
LIMIT_WAIT = 65.0
REFUSED = "agent answer refused: "
EARLIER_LENGTH = 600  # the most the API takes for one earlier line

_PROFILE = {
    "skin_type": "oily",
    "acne_prone": "yes",
    "dehydrated": "no",
    "sensitive": "yes",
    "top_goal": "breakouts",
    "other_concerns": [],
    "weather": "hot_humid",
    "air_conditioning": False,
    "avoid_list": [],
    "budget_bdt": 2000,
}
_SERUM = {
    "category": "TARGETED",
    "time_of_day": "EVENING",
    "name": "My retinol serum",
    "ingredient_text": "Water, Retinol, Glycerin, Butylene Glycol, Panthenol, Squalane",
}


class Meter(logging.Handler):
    """Counts AI calls and tokens from the log lines the AI adapters already write."""

    def __init__(self) -> None:
        super().__init__()
        self.reset()

    def reset(self) -> None:
        self.calls = self.tokens = 0
        self.limit_reached = False
        self.refused: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        line = record.getMessage()
        if line.startswith("ai limit reached"):
            self.limit_reached = True
        elif line.startswith(REFUSED):
            self.refused.append(line.removeprefix(REFUSED))
        elif line.startswith("ai call"):
            self.calls += 1
            self.tokens += sum(int(n) for n in re.findall(r"\b(?:in|out)=(\d+)", line))
            self.limit_reached |= "status=429" in line


def _checked(response: Any) -> Any:
    if response.status_code >= 400:
        raise RuntimeError(f"The app refused: {response.status_code} {response.text}")
    return response.json() if response.content else None


def _new_user(app: FastAPI) -> TestClient:
    client = TestClient(
        app, base_url="https://testserver", headers={"Content-Type": "application/json"}
    )
    account = {
        "email": f"exam-{uuid.uuid4().hex}@example.com",
        "password": str(uuid.uuid4()),
        "age_band": "18-49",
    }
    _checked(client.post("/api/auth/register", json=account))
    return client


def _prepare(client: TestClient, pregnant: bool) -> None:
    health: dict[str, Any] = dict.fromkeys(
        ("prescription", "isotretinoin_now", "isotretinoin_finished", "procedure"), "no"
    )
    health["pregnant"] = "yes" if pregnant else "no"
    health["conditions"] = {"selected": [], "skipped": False}
    signs = {sign.value: "no" for sign in WarningSign}
    _checked(client.put("/api/profile", json=_PROFILE))
    _checked(
        client.post("/api/safety/assessments", json={"warning_signs": signs, "health": health})
    )
    _checked(client.post("/api/routine/own-products", json=_SERUM))


def _earlier(question: Question, reply: Reply) -> list[dict[str, str]]:
    """The lines the page sends along: the question, and the answer with the names shown."""
    shown = ", ".join(f"{card.display_name} ({card.price_bdt} taka)" for card in reply.cards)
    behind = f" Shown: {shown}." if shown else ""
    return [
        {"role": "user", "text": question.ask},
        {"role": "assistant", "text": reply.text[: EARLIER_LENGTH - len(behind)] + behind},
    ]


def _ask(app: FastAPI, question: Question, before: Reply | None, meter: Meter) -> Reply:
    client = _new_user(app)
    try:
        _prepare(client, question.pregnant)
        body: dict[str, Any] = {"message": question.ask}
        if question.after and before:
            body["earlier"] = _earlier(QUESTIONS[question.after - 1], before)
        meter.reset()
        started = time.monotonic()
        said = _checked(client.post("/api/agent/ask", json=body))
        seconds = time.monotonic() - started
    finally:
        _checked(client.request("DELETE", "/api/me", json={}))
    shown = [r["product"] for search in said["searches"] for r in search["recommendations"]]
    with app.state.engine.connect() as connection:
        products = SqlProductRepository(connection)
        cards = tuple(p for s in shown if (p := products.get(uuid.UUID(s["id"]))) is not None)
        everything = [p for category in Category for p in products.in_category(category)]
    return Reply(
        kind=said["kind"],
        text=said["text"],
        cards=cards,
        notes=tuple(tuple(note["summary"] for note in s["reviews"]) for s in shown),
        steps=tuple(said["steps"]),
        named=tuple(names_in(" | ".join([said["text"], *said["steps"]]), everything)),
        calls=meter.calls,
        tokens=meter.tokens,
        seconds=seconds,
        refused=tuple(meter.refused),
    )


def run_exam(
    app: FastAPI,
    numbers: Sequence[int],
    wait: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> tuple[list[Outcome], list[int]]:
    """The outcomes, and the questions that were not asked because the AI limit was reached. Such
    a question is not a wrong answer, so it is left out of the score."""
    log = logging.getLogger("skinwise")
    level, meter = log.level, Meter()
    log.setLevel(logging.DEBUG)
    log.addHandler(meter)
    done: list[Outcome] = []
    replies: dict[int, Reply] = {}
    try:
        for place, number in enumerate(numbers):
            question = QUESTIONS[number - 1]
            before = replies.get(question.after) if question.after else None
            for last_try in (False, True):
                reply = _ask(app, question, before, meter)
                limited = meter.limit_reached and reply.kind in ("unavailable", "partial")
                if not limited:
                    break
                if last_try:
                    return done, list(numbers[place:])
                say(f"\n{number:>2}. The AI limit is reached. Trying once more in a minute.")
                wait(LIMIT_WAIT)
            replies[number] = reply
            done.append(Outcome(question, reply, failures(question, reply, before)))
            say("\n".join(lines_of(done[-1])))
            if reply.tokens and place < len(numbers) - 1:
                wait(reply.tokens * 60 / TOKENS_A_MINUTE)  # the free tokens fill up again
        return done, []
    finally:
        log.removeHandler(meter)
        log.setLevel(level)
