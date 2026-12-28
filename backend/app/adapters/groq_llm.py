"""The Groq adapter: a free key, no card (feature 25). LangChain's ChatGroq makes the calls (D-38).

LangChain's own retries are off: they would use up the free limit, and the service falls back to
code anyway. The helper model gets one more try when it wrote broken JSON, or when the limit of
the minute is over within seconds.
Logs hold the job, model, time and token counts or the error type: never the key, the prompt or
the answer.
"""

import json
import logging
import re
import time
from collections.abc import Sequence
from typing import Any

import groq
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_groq import ChatGroq
from pydantic import SecretStr

from app.adapters.llm_jobs import LlmJobs
from app.services.ai_service import AGENT, HELPER_JOBS, STAND_IN
from app.services.ports import AgentRequest, AgentTurn, ChatLine, LlmUnavailable, ToolCall

logger = logging.getLogger("skinwise")
# These packages write whole prompts and answers at the debug level.
for _name in ("groq", "httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)

# The free plan counts tokens per minute, and the room asked for may count too.
MAX_OUTPUT_TOKENS = 1500
AGENT_OUTPUT_TOKENS = 700
HELPER_OUTPUT_TOKENS = 900  # up to four helpers share one minute
WAIT_AT_MOST = 12.0  # seconds


class _UnreadableCall(LlmUnavailable):
    """The model wrote a tool call or an answer that is not the JSON asked for. Groq answers 400."""


class GroqLlm(LlmJobs):
    def __init__(self, api_key: str, model: str, helper_model: str = "") -> None:
        if not api_key:
            raise ValueError("GROQ_API_KEY is empty")
        self._main = _chat(api_key, model)
        self._helper = _chat(api_key, helper_model or model)  # each model has its own free limit

    def _call(
        self,
        job: str,
        system: str,
        payload: dict[str, Any],
        schema: dict[str, Any],
        max_tokens: int,
        timeout: float,
    ) -> str:
        room = HELPER_OUTPUT_TOKENS if job in HELPER_JOBS else MAX_OUTPUT_TOKENS
        message, finish = self._send(
            job,
            [SystemMessage(system), HumanMessage(json.dumps(payload, ensure_ascii=False))],
            timeout,
            max_completion_tokens=min(max_tokens, room),
            response_format={
                "type": "json_schema",
                "json_schema": {"name": job, "strict": True, "schema": schema},
            },
        )
        return _whole_text(job, message, finish)

    def next_step(self, request: AgentRequest) -> AgentTurn:
        """One move of the agent. The model asks for one tool at a time; more are ignored."""
        messages: list[BaseMessage] = [SystemMessage(request.system)]
        messages += [_chat_line(line) for line in request.conversation]
        for step in request.steps:
            # The arguments go back exactly as the model wrote them, also when they are not JSON.
            messages.append(AIMessage("", additional_kwargs={"tool_calls": [_call_out(step.call)]}))
            messages.append(ToolMessage(step.result, tool_call_id=step.call.id))
        options: dict[str, Any] = {}
        if request.tools:
            options["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": dict(tool.parameters),
                    },
                }
                for tool in request.tools
            ]
            # Our own code checks the tool name and input, and can tell the AI what was wrong.
            options["disable_tool_validation"] = True
        job = STAND_IN if request.stand_in else AGENT
        try:
            message, finish = self._send(
                job, messages, request.timeout, max_completion_tokens=AGENT_OUTPUT_TOKENS, **options
            )
        except _UnreadableCall:
            return AgentTurn(None, None)
        # As Groq sent it: LangChain's own list has already read the arguments as JSON.
        if calls := message.additional_kwargs.get("tool_calls"):
            try:
                function = calls[0]["function"]
                # The model sometimes writes "functions.give_answer" or "name=give_answer".
                name = re.split(r"[.=]", function["name"])[-1]
                return AgentTurn(ToolCall(str(calls[0]["id"]), name, function["arguments"]), None)
            except (KeyError, IndexError, TypeError):
                raise LlmUnavailable(job) from None
        return AgentTurn(None, _whole_text(job, message, finish))

    def _send(
        self, job: str, messages: Sequence[BaseMessage], timeout: float, **options: Any
    ) -> tuple[AIMessage, str]:
        """The answer message and why it ended, or LlmUnavailable."""
        try:
            return self._send_once(job, messages, timeout, options)
        except LlmUnavailable as limit:
            wait = 0.0 if isinstance(limit, _UnreadableCall) else limit.retry_after
            if job not in HELPER_JOBS or wait is None or wait > WAIT_AT_MOST:
                raise
            time.sleep(wait)
            return self._send_once(job, messages, timeout, options)

    def _send_once(
        self, job: str, messages: Sequence[BaseMessage], timeout: float, options: dict[str, Any]
    ) -> tuple[AIMessage, str]:
        chat = self._helper if job in HELPER_JOBS else self._main
        started = time.monotonic()
        try:
            message = chat.invoke(list(messages), timeout=timeout, **options)
            finish = str(message.response_metadata["finish_reason"])
        except groq.APIStatusError as error:
            code = _error_code(error)
            logger.warning(
                "ai call failed (provider=groq, job=%s, status=%d, code=%s)",
                job,
                error.status_code,
                code,
            )
            if code in ("tool_use_failed", "json_validate_failed"):
                raise _UnreadableCall(job) from None
            raise LlmUnavailable(job, _retry_after(error)) from None
        except (groq.GroqError, ValueError, KeyError, IndexError, TypeError) as error:
            logger.warning(
                "ai call failed (provider=groq, job=%s, error=%s)", job, type(error).__name__
            )
            raise LlmUnavailable(job) from None
        usage = message.usage_metadata
        logger.info(
            "ai call (provider=groq, job=%s, model=%s, ms=%d, stop=%s, in=%s, out=%s)",
            job,
            chat.model_name,
            int((time.monotonic() - started) * 1000),
            finish,
            usage and usage["input_tokens"],
            usage and usage["output_tokens"],
        )
        return message, finish


def _chat(api_key: str, model: str) -> ChatGroq:
    return ChatGroq(
        model_name=model,
        api_key=SecretStr(api_key),
        reasoning_effort="low",
        temperature=1,  # Groq's own default; LangChain would send 0.7
        max_retries=0,
    )


def _chat_line(line: ChatLine) -> BaseMessage:
    return HumanMessage(line.text) if line.role == "user" else AIMessage(line.text)


def _whole_text(job: str, message: AIMessage, finish: str) -> str:
    text = message.content
    if finish != "stop" or not isinstance(text, str) or not text:
        raise LlmUnavailable(job)
    return text


def _error_code(error: groq.APIStatusError) -> str:
    """Groq's short word for the problem. The rest of the body may hold the answer: not logged."""
    try:
        code = str(error.response.json()["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return "unknown"
    return code if re.fullmatch(r"[a-z_]{1,40}", code) else "unknown"


def _retry_after(error: groq.APIStatusError) -> float | None:
    """How long a reached limit lasts: seconds for the minute limit, much more for the day's."""
    if error.status_code != 429:
        return None
    try:
        return float(error.response.headers["Retry-After"])
    except (KeyError, ValueError):
        return None


def _call_out(call: ToolCall) -> dict[str, Any]:
    function = {"name": call.name, "arguments": call.arguments}
    return {"id": call.id, "type": "function", "function": function}
