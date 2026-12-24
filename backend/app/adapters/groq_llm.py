"""The Groq adapter: a free key, no card (feature 25). One plain HTTPS call per job.

Never retried: a retry would use up the free limit, and the service falls back to code anyway.
Logs hold the job, model, time and token counts or the error type: never the key, the prompt or
the answer.
"""

import json
import logging
import re
import time
import urllib.error
import urllib.request
from typing import Any

from app.adapters.llm_jobs import LlmJobs
from app.services.ports import AgentRequest, AgentTurn, LlmUnavailable, ToolCall

logger = logging.getLogger("skinwise")

URL = "https://api.groq.com/openai/v1/chat/completions"
# The free plan counts tokens per minute, and the room asked for may count too.
MAX_OUTPUT_TOKENS = 1500
AGENT_OUTPUT_TOKENS = 700


class _UnreadableCall(LlmUnavailable):
    """The model wrote a tool call that is not JSON. Groq answers 400."""


class GroqLlm(LlmJobs):
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ValueError("GROQ_API_KEY is empty")
        self._key = api_key
        self._model = model

    def _call(
        self,
        job: str,
        system: str,
        payload: dict[str, Any],
        schema: dict[str, Any],
        max_tokens: int,
        timeout: float,
    ) -> str:
        body = {
            "max_completion_tokens": min(max_tokens, MAX_OUTPUT_TOKENS),
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": job, "strict": True, "schema": schema},
            },
        }
        message, finish = self._send(job, body, timeout)
        text = message.get("content")
        if finish != "stop" or not isinstance(text, str) or not text:
            raise LlmUnavailable(job)
        return text

    def next_step(self, request: AgentRequest) -> AgentTurn:
        """One move of the agent. The model asks for one tool at a time; more are ignored."""
        messages: list[dict[str, Any]] = [{"role": "system", "content": request.system}]
        messages += [{"role": line.role, "content": line.text} for line in request.conversation]
        for step in request.steps:
            messages.append({"role": "assistant", "tool_calls": [_call_out(step.call)]})
            messages.append({"role": "tool", "tool_call_id": step.call.id, "content": step.result})
        body = {
            # Our own code checks the tool name and input, and can tell the AI what was wrong.
            "disable_tool_validation": True,
            "max_completion_tokens": AGENT_OUTPUT_TOKENS,
            "messages": messages,
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.parameters,
                    },
                }
                for tool in request.tools
            ],
        }
        try:
            message, finish = self._send("agent", body, request.timeout)
        except _UnreadableCall:
            return AgentTurn(None, None)
        try:
            if calls := message.get("tool_calls"):
                function = calls[0]["function"]
                # The model sometimes writes "functions.give_answer" or "name=give_answer".
                name = re.split(r"[.=]", function["name"])[-1]
                call = ToolCall(str(calls[0]["id"]), name, function["arguments"])
                return AgentTurn(call, None)
        except (KeyError, IndexError, TypeError):
            raise LlmUnavailable("agent") from None
        text = message.get("content")
        if finish != "stop" or not isinstance(text, str) or not text:
            raise LlmUnavailable("agent")
        return AgentTurn(None, text)

    def _send(self, job: str, body: dict[str, Any], timeout: float) -> tuple[dict[str, Any], str]:
        """The answer message and why it ended, or LlmUnavailable."""
        body = {"model": self._model, "reasoning_effort": "low", **body}
        request = urllib.request.Request(
            URL,
            data=json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
                "User-Agent": "backend/1.0",  # the default Python name is refused
            },
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                answer = json.loads(response.read())
            choice = answer["choices"][0]
            message: dict[str, Any] = dict(choice["message"])
            finish = str(choice["finish_reason"])
        except urllib.error.HTTPError as error:
            code = _error_code(error)
            logger.warning(
                "ai call failed (provider=groq, job=%s, status=%d, code=%s)",
                job,
                error.code,
                code,
            )
            raise (_UnreadableCall if code == "tool_use_failed" else LlmUnavailable)(job) from None
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            logger.warning(
                "ai call failed (provider=groq, job=%s, error=%s)", job, type(error).__name__
            )
            raise LlmUnavailable(job) from None
        usage = answer.get("usage") or {}
        logger.info(
            "ai call (provider=groq, job=%s, model=%s, ms=%d, stop=%s, in=%s, out=%s)",
            job,
            self._model,
            int((time.monotonic() - started) * 1000),
            finish,
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
        )
        return message, finish


def _error_code(error: urllib.error.HTTPError) -> str:
    """Groq's short word for the problem. The rest of the body may hold the answer: not logged."""
    try:
        code = str(json.loads(error.read())["error"]["code"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "unknown"
    return code if re.fullmatch(r"[a-z_]{1,40}", code) else "unknown"


def _call_out(call: ToolCall) -> dict[str, Any]:
    function = {"name": call.name, "arguments": call.arguments}
    return {"id": call.id, "type": "function", "function": function}
