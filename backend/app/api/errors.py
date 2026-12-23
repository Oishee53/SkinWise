"""Every error leaves the API as code, message and next_action."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.services.refusal import Refused

logger = logging.getLogger("skinwise")


class ErrorBody(BaseModel):
    code: str
    message: str
    next_action: str


def error_responses(*codes: int) -> dict[int | str, dict[str, Any]]:
    """The OpenAPI `responses` for routes that can fail with these status codes."""
    return {code: {"model": ErrorBody} for code in codes}


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, next_action: str) -> None:
        super().__init__(code)
        self.status = status
        self.body = ErrorBody(code=code, message=message, next_action=next_action)


HTTP_ERRORS = {
    404: ("not_found", "That page does not exist.", "Go back to the home page."),
    405: ("method_not_allowed", "That action is not allowed here.", "Go back and try again."),
}

INTERNAL_ERROR = ErrorBody(
    code="internal_error", message="Something went wrong.", next_action="Try again."
)


def _response(status: int, body: ErrorBody, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


async def _app_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    return _response(error.status, error.body)


async def _refused(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, Refused)
    body = ErrorBody(code=error.code, message=error.message, next_action=error.next_action)
    return _response(error.status, body)


async def _http_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, HTTPException)
    code, message, next_action = HTTP_ERRORS.get(
        error.status_code, ("request_failed", "The request failed.", "Try again.")
    )
    body = ErrorBody(code=code, message=message, next_action=next_action)
    return _response(error.status_code, body, dict(error.headers or {}))


async def _invalid_input(request: Request, error: Exception) -> JSONResponse:
    # FastAPI's own 422 body repeats the rejected input (a password, for example), so it is
    # replaced; the message does not say which field was wrong.
    body = ErrorBody(
        code="invalid_request",
        message="Some of the information you sent is not valid.",
        next_action="Check what you entered and try again.",
    )
    return _response(422, body)


class UnexpectedErrorMiddleware:
    """Turns any other error into a 500 and logs its type only.

    Starlette's own 500 handler sends the response and then re-raises, so the server would log
    the full error text, which can repeat what the user sent. This catches the error instead.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracking_send(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception as error:
            logger.error("unexpected error (%s)", type(error).__name__)
            if not started:
                await _response(500, INTERNAL_ERROR)(scope, receive, send)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(Refused, _refused)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _invalid_input)
    app.add_middleware(UnexpectedErrorMiddleware)
