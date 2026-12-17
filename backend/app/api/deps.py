"""Things every route can ask for: a database connection, the auth service, the logged-in user."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Connection

from app.adapters.db.assessment_repository import SqlAssessmentRepository
from app.adapters.db.profile_repository import SqlProfileRepository
from app.adapters.db.session_repository import SqlSessionRepository
from app.adapters.db.user_repository import SqlUserRepository
from app.api.errors import AppError
from app.api.security import COOKIE_NAME
from app.services.assessment_service import AssessmentService
from app.services.auth_service import AuthService, User, hash_token
from app.services.profile_service import ProfileService


def utc_now() -> datetime:
    return datetime.now(UTC)


def get_connection(request: Request) -> Iterator[Connection]:
    """One connection per request. Nothing is saved unless the route calls commit()."""
    with request.app.state.engine.connect() as connection:
        yield connection


ConnectionDep = Annotated[Connection, Depends(get_connection)]


def get_auth_service(connection: ConnectionDep) -> AuthService:
    return AuthService(SqlUserRepository(connection), SqlSessionRepository(connection))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def current_user(request: Request, service: AuthServiceDep) -> User:
    token = request.cookies.get(COOKIE_NAME)
    user = service.user_for_token(token, utc_now()) if token else None
    if user is None:
        raise AppError(401, "not_logged_in", "You are not logged in.", "Log in and try again.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def get_assessment_service(connection: ConnectionDep) -> AssessmentService:
    return AssessmentService(SqlAssessmentRepository(connection))


AssessmentServiceDep = Annotated[AssessmentService, Depends(get_assessment_service)]


def get_profile_service(connection: ConnectionDep) -> ProfileService:
    return ProfileService(SqlProfileRepository(connection))


ProfileServiceDep = Annotated[ProfileService, Depends(get_profile_service)]


def session_hash_of(request: Request) -> str:
    """The hash of this request's login cookie. Call it only after `current_user` passed."""
    return hash_token(request.cookies.get(COOKIE_NAME, ""))


def require_safety_gate(request: Request, user: CurrentUser, service: AssessmentServiceDep) -> None:
    """Every route that searches, chooses or starts must depend on this (feature B onwards)."""
    if not service.gate_allows(user.id, session_hash_of(request), utc_now()):
        raise AppError(
            403,
            "safety_check_required",
            "Please do the safety check first.",
            "Answer the safety questions again.",
        )
