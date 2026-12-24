"""The Claude adapter: the only module that imports the Anthropic SDK (doc 02, D-05).

Logs hold the job, model, time, stop reason and token counts only: never the prompt or answer.
"""

import json
import logging
import time
from typing import Any

import anthropic

from app.adapters.llm_jobs import LlmJobs
from app.services.ports import LlmUnavailable

logger = logging.getLogger("skinwise")

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ClaudeLlm(LlmJobs):
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is empty")
        # No SDK retries: one call per job, the service falls back to code (doc 02).
        self._client = anthropic.Anthropic(api_key=api_key, max_retries=0)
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
        started = time.monotonic()
        try:
            response = self._client.with_options(timeout=timeout).beta.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": schema},
                },
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except anthropic.APIError as error:
            logger.warning("ai call failed (job=%s, error=%s)", job, type(error).__name__)
            raise LlmUnavailable(job) from None
        logger.info(
            "ai call (job=%s, model=%s, ms=%d, stop=%s, in=%s, out=%s)",
            job,
            response.model,
            int((time.monotonic() - started) * 1000),
            response.stop_reason,
            response.usage.input_tokens,
            response.usage.output_tokens,
        )
        if response.stop_reason != "end_turn":
            raise LlmUnavailable(job)
        text = next((block.text for block in response.content if block.type == "text"), None)
        if text is None:
            raise LlmUnavailable(job)
        return text
