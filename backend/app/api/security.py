"""Cross-site request checks and the session cookie."""

from datetime import timedelta
from urllib.parse import urlsplit

from fastapi import Request, Response

from app.api.errors import AppError

COOKIE_NAME = "skinwise_session"
COOKIE_MAX_AGE = int(timedelta(days=7).total_seconds())
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def check_request_origin(request: Request) -> None:
    """Every state-changing request must be JSON and, if it names an origin, our own.

    A form on another site cannot send JSON, and a script on another site sends its origin.
    """
    if request.method in SAFE_METHODS:
        return
    origin = request.headers.get("origin")
    if origin is not None and urlsplit(origin).netloc != request.headers.get("host"):
        raise AppError(
            403, "wrong_origin", "That request came from another site.", "Use SkinWise directly."
        )
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise AppError(
            415, "json_required", "That request was not in the right format.", "Reload the page."
        )


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME, token, max_age=COOKIE_MAX_AGE, path="/", httponly=True, samesite="lax"
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="lax")
