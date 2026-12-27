"""The Groq adapter with a stand-in for the network. The real service is never called."""

import io
import json
import logging
import urllib.error
import urllib.request
from email.message import Message
from typing import Any

import pytest

from app.adapters.groq_llm import GroqLlm
from app.config import ConfigError, load_settings
from app.main import create_llm
from app.services.ports import (
    AgentRequest,
    AgentStep,
    ChatLine,
    ComposeRequest,
    LlmUnavailable,
    ReactionReadRequest,
    ShortlistCandidate,
    ShortlistRequest,
    ToolCall,
    ToolSpec,
)

KEY = "test-key-not-real"
CREAM = ShortlistCandidate("3f0c-long-id-a", "Cream A", 900, ("Water", "Glycerin"))
GEL = ShortlistCandidate("77aa-long-id-b", "Gel B", 1200, ("Water", "Betaine"))
SHORTLIST = ShortlistRequest("MOISTURISER", {"skin_type": "oily"}, (CREAM, GEL))


class Network:
    def __init__(self, monkeypatch: pytest.MonkeyPatch, reply: Any, finish: str = "stop") -> None:
        self.reply, self.finish = reply, finish
        self.requests: list[urllib.request.Request] = []
        monkeypatch.setattr(urllib.request, "urlopen", self.open)

    def open(self, request: urllib.request.Request, timeout: float) -> io.BytesIO:
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        content = self.reply if isinstance(self.reply, str) else json.dumps(self.reply)
        choice = {"message": {"content": content}, "finish_reason": self.finish}
        return io.BytesIO(json.dumps({"choices": [choice], "usage": {}}).encode())

    def body(self) -> dict[str, Any]:
        data = self.requests[0].data
        assert isinstance(data, bytes)
        result: dict[str, Any] = json.loads(data)
        return result


def http_error(status: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", status, "no", Message(), None)


@pytest.mark.parametrize(
    "failure",
    [http_error(429), http_error(401), http_error(500), TimeoutError(), OSError("offline")],
)
def test_every_network_failure_means_use_the_code_fallback(
    monkeypatch: pytest.MonkeyPatch, failure: Exception
) -> None:
    network = Network(monkeypatch, failure)
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").shortlist(SHORTLIST)
    assert len(network.requests) == 1  # never retried: a retry would use up the free limit


@pytest.mark.parametrize("reply", ["not json", {"ranked": "wrong"}, {"other": 1}, ""])
def test_a_broken_answer_means_use_the_code_fallback(
    monkeypatch: pytest.MonkeyPatch, reply: Any
) -> None:
    Network(monkeypatch, reply)
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").shortlist(SHORTLIST)


def test_a_cut_off_answer_is_not_used(monkeypatch: pytest.MonkeyPatch) -> None:
    Network(monkeypatch, {"ranked": []}, finish="length")
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").shortlist(SHORTLIST)


def test_an_id_that_was_never_sent_is_not_used(monkeypatch: pytest.MonkeyPatch) -> None:
    Network(monkeypatch, {"ranked": [{"id": "9", "reason": None, "caution": None}]})
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").shortlist(SHORTLIST)


def test_the_shortlist_uses_short_ids_and_gives_the_real_ones_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    network = Network(
        monkeypatch,
        {
            "ranked": [
                {"id": "2", "reason": "Light", "caution": None},
                {"id": "1", "reason": None, "caution": None},
            ]
        },
    )
    answer = GroqLlm(KEY, "m").shortlist(SHORTLIST)
    assert answer.ranked_ids == (GEL.id, CREAM.id)
    assert answer.explanations[GEL.id] == ("Light", None)
    sent = json.dumps(network.body())
    assert CREAM.id not in sent and '"strict": true' in sent


def test_compose_gives_the_real_ids_back(monkeypatch: pytest.MonkeyPatch) -> None:
    Network(monkeypatch, {"picks": [{"category": "MOISTURISER", "id": "2"}], "why_together": "ok"})
    answer = GroqLlm(KEY, "m").compose(ComposeRequest({}, {"MOISTURISER": (CREAM, GEL)}))
    assert answer.picks == {"MOISTURISER": GEL.id}


def test_reading_a_reaction_gives_the_real_item_back(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = {
        "item_id": "1",
        "symptoms": ["redness"],
        "warning_signs": [],
        "onset": None,
        "strength": None,
        "eased_after_washing": None,
        "off_topic": False,
    }
    Network(monkeypatch, reply)
    answer = GroqLlm(KEY, "m").read_reaction(ReactionReadRequest("red", (("item-x", "Cream"),)))
    assert (answer.item_id, answer.symptoms) == ("item-x", ("redness",))


def test_the_key_and_the_message_are_never_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    Network(monkeypatch, http_error(400))
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").read_reaction(ReactionReadRequest("my private words", ()))
    assert "groq" in caplog.text
    assert KEY not in caplog.text and "private" not in caplog.text


@pytest.mark.parametrize(
    ("status", "header", "expected"),
    [(429, "864", 864.0), (429, "7.5", 7.5), (429, "soon", None), (429, None, None),
     (500, "864", None)],
)  # fmt: skip
def test_the_waiting_time_of_a_limit_is_passed_on(
    monkeypatch: pytest.MonkeyPatch, status: int, header: str | None, expected: float | None
) -> None:
    error = http_error(status)
    if header is not None:
        error.headers["Retry-After"] = header
    Network(monkeypatch, error)
    monkeypatch.setattr("app.adapters.groq_llm.time.sleep", lambda _: None)
    with pytest.raises(LlmUnavailable) as raised:
        GroqLlm(KEY, "m").shortlist(SHORTLIST)
    assert raised.value.retry_after == expected


def test_groq_without_a_key_stops_startup_and_names_the_setting() -> None:
    settings = load_settings({"DATABASE_URL": "x", "LLM_PROVIDER": "groq"})
    with pytest.raises(ConfigError, match="GROQ_API_KEY"):
        create_llm(settings)


# The agent: one tool call for each request

TOOL = ToolSpec("find_products", "Find", {"type": "object", "properties": {}})
STEP = AgentStep(ToolCall("c1", "find_products", '{"a": 1}'), '{"products": []}')
AGENT = AgentRequest("rules", (ChatLine("user", "hello"),), (STEP,), (TOOL,), 20.0)


class ToolNetwork(Network):
    def open(self, request: urllib.request.Request, timeout: float) -> io.BytesIO:
        self.requests.append(request)
        choice = {"message": self.reply, "finish_reason": self.finish}
        return io.BytesIO(json.dumps({"choices": [choice]}).encode())


def tool_reply(name: str) -> dict[str, Any]:
    function = {"name": name, "arguments": '{"category": "SUNSCREEN"}'}
    return {"id": "c2", "type": "function", "function": function}


def test_the_agent_gets_the_first_tool_call_and_sends_the_earlier_steps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reply = {"content": None, "tool_calls": [tool_reply("find_products"), tool_reply("other")]}
    network = ToolNetwork(monkeypatch, reply, finish="tool_calls")
    turn = GroqLlm(KEY, "m").next_step(AGENT)
    assert turn.call == ToolCall("c2", "find_products", '{"category": "SUNSCREEN"}')
    body = network.body()
    assert [m["role"] for m in body["messages"]] == ["system", "user", "assistant", "tool"]
    assert body["messages"][3]["tool_call_id"] == "c1"
    assert body["tools"][0]["function"]["name"] == "find_products"
    assert "response_format" not in body  # Groq does not allow it together with tools


def test_the_agent_may_answer_in_plain_text(monkeypatch: pytest.MonkeyPatch) -> None:
    ToolNetwork(monkeypatch, {"content": "Which type?"})
    turn = GroqLlm(KEY, "m").next_step(AGENT)
    assert (turn.call, turn.text) == (None, "Which type?")


@pytest.mark.parametrize(
    ("reply", "finish"),
    [
        ({"content": None}, "stop"),
        ({"content": "cut"}, "length"),
        ({"tool_calls": [{"id": "x"}]}, "tool_calls"),
    ],
)
def test_a_broken_agent_reply_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, reply: Any, finish: str
) -> None:
    ToolNetwork(monkeypatch, reply, finish=finish)
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").next_step(AGENT)


def test_groq_hands_over_every_tool_call_and_our_code_checks_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Groq refused a whole answer because the model wrote "name=give_answer"."""
    network = ToolNetwork(monkeypatch, {"content": "x"})
    GroqLlm(KEY, "m").next_step(AGENT)
    assert network.body()["disable_tool_validation"] is True


@pytest.mark.parametrize(
    "written", ["functions.give_answer", "name=give_answer", "name=functions.give_answer"]
)
def test_the_prefix_the_model_sometimes_adds_to_a_tool_name_is_removed(
    monkeypatch: pytest.MonkeyPatch, written: str
) -> None:
    reply = {"tool_calls": [tool_reply(written)]}
    ToolNetwork(monkeypatch, reply, finish="tool_calls")
    turn = GroqLlm(KEY, "m").next_step(AGENT)
    assert turn.call is not None and turn.call.name == "give_answer"


def test_a_tool_call_groq_cannot_read_is_handed_over_so_the_agent_can_be_told(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    reply = {"error": {"code": "tool_use_failed", "failed_generation": "{name: private words"}}
    body = io.BytesIO(json.dumps(reply).encode())
    Network(monkeypatch, urllib.error.HTTPError("https://x", 400, "no", Message(), body))
    turn = GroqLlm(KEY, "m").next_step(AGENT)
    assert (turn.call, turn.text) == (None, None)
    assert "tool_use_failed" in caplog.text and "private" not in caplog.text


# The minute limit: four helpers at the same time can be a little too much for the free plan


def limited(monkeypatch: pytest.MonkeyPatch, wait: str) -> tuple[Network, list[float]]:
    """The first call meets the limit, the second one is answered."""
    network = Network(monkeypatch, {"ranked": []})
    error, waits = http_error(429), list[float]()
    error.headers["Retry-After"] = wait
    answered = network.open

    def open_(request: urllib.request.Request, timeout: float) -> io.BytesIO:
        if network.requests:
            return answered(request, timeout)
        network.requests.append(request)
        raise error

    monkeypatch.setattr(urllib.request, "urlopen", open_)
    monkeypatch.setattr("app.adapters.groq_llm.time.sleep", waits.append)
    return network, waits


def test_a_helper_waits_once_when_the_minute_limit_is_nearly_over(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    network, waits = limited(monkeypatch, "4")
    assert GroqLlm(KEY, "m").shortlist(SHORTLIST).ranked_ids == ()
    assert waits == [4.0] and len(network.requests) == 2


def test_no_helper_waits_long_for_a_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    network, waits = limited(monkeypatch, "864")
    with pytest.raises(LlmUnavailable):
        GroqLlm(KEY, "m").shortlist(SHORTLIST)
    assert waits == [] and len(network.requests) == 1


def test_a_helper_reserves_few_answer_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    network = Network(monkeypatch, {"ranked": []})
    GroqLlm(KEY, "m").shortlist(SHORTLIST)
    assert network.body()["max_completion_tokens"] <= 900  # four of them share 8,000 a minute


@pytest.mark.parametrize("broken_answers", [1, 2])
def test_a_helper_tries_once_more_when_the_model_wrote_broken_json(
    monkeypatch: pytest.MonkeyPatch, broken_answers: int
) -> None:
    network = Network(monkeypatch, {"ranked": []})
    answered = network.open

    def open_(request: urllib.request.Request, timeout: float) -> io.BytesIO:
        if len(network.requests) >= broken_answers:
            return answered(request, timeout)
        network.requests.append(request)
        body = io.BytesIO(b'{"error": {"code": "json_validate_failed"}}')
        raise urllib.error.HTTPError("https://x", 400, "no", Message(), body)

    monkeypatch.setattr(urllib.request, "urlopen", open_)
    if broken_answers == 1:
        assert GroqLlm(KEY, "m").shortlist(SHORTLIST).ranked_ids == ()
    else:
        with pytest.raises(LlmUnavailable):
            GroqLlm(KEY, "m").shortlist(SHORTLIST)
    assert len(network.requests) == 2
