"""Things every route can ask for: a database connection, the auth service, the logged-in user."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Connection, Engine

from app.adapters.db.assessment_repository import SqlAssessmentRepository
from app.adapters.db.chat_repository import SqlChatRepository
from app.adapters.db.checkin_repository import SqlAiCallRepository, SqlCheckinRepository
from app.adapters.db.history_repository import SqlHistoryRepository
from app.adapters.db.product_repository import SqlProductRepository
from app.adapters.db.profile_repository import SqlProfileRepository
from app.adapters.db.routine_repository import SqlRoutineRepository
from app.adapters.db.search_repository import SqlSearchRepository
from app.adapters.db.session_repository import SqlSessionRepository
from app.adapters.db.shop_lock import shop_is_free
from app.adapters.db.user_repository import SqlUserRepository
from app.api.errors import AppError
from app.api.security import COOKIE_NAME
from app.config import Settings
from app.domain.safety_outcome import StoredAssessment
from app.services.ai_service import AiService
from app.services.assessment_service import AssessmentService
from app.services.auth_service import AuthService, User, hash_token
from app.services.catalogue_service import FetchedProduct, store
from app.services.live_check import LiveCheck, Shop
from app.services.ports import LlmClient, Repos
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


def get_repos(connection: ConnectionDep) -> Repos:
    return Repos(
        assessments=SqlAssessmentRepository(connection),
        profiles=SqlProfileRepository(connection),
        products=SqlProductRepository(connection),
        routine=SqlRoutineRepository(connection),
        searches=SqlSearchRepository(connection),
        history=SqlHistoryRepository(connection),
        checkins=SqlCheckinRepository(connection),
        ai_calls=SqlAiCallRepository(connection),
        chats=SqlChatRepository(connection),
    )


ReposDep = Annotated[Repos, Depends(get_repos)]


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_ai_service(request: Request, repos: ReposDep) -> AiService:
    llm: LlmClient = request.app.state.llm
    settings = get_settings(request)
    own = settings.llm_provider == "groq" and settings.groq_helper_model != settings.groq_model
    return AiService(
        repos.ai_calls, llm, settings.ai_daily_call_limit, utc_now(), own_helper_model=own
    )


AiServiceDep = Annotated[AiService, Depends(get_ai_service)]


def get_live_check(request: Request, connection: ConnectionDep) -> LiveCheck | None:
    """What it reads is saved at once and apart from the request: other users can use it, and
    nobody waits for this question to end."""
    shop: Shop | None = request.app.state.shop
    engine: Engine = request.app.state.engine
    now = utc_now()
    if shop is None:
        return None

    def save(page: FetchedProduct) -> None:
        with engine.begin() as own:
            store([page], SqlProductRepository(own), now)

    def gone(url: str) -> None:
        with engine.begin() as own:
            SqlProductRepository(own).mark_gone(url, now)

    return LiveCheck(shop, save, gone, now, free=lambda: shop_is_free(connection))


LiveCheckDep = Annotated[LiveCheck | None, Depends(get_live_check)]


def require_safety_gate(
    request: Request, user: CurrentUser, service: AssessmentServiceDep, repos: ReposDep
) -> StoredAssessment:
    """Every route that searches, chooses or starts must depend on this (feature B onwards).

    A waiting reaction safety question also closes the gate (slice 6c)."""
    if repos.history.has_waiting_question(user.id):
        raise AppError(
            403,
            "reaction_question_waiting",
            "Please answer the safety question about your reaction first.",
            "Open your reaction report.",
        )
    if not service.gate_allows(user.id, session_hash_of(request), utc_now()):
        raise AppError(
            403,
            "safety_check_required",
            "Please do the safety check first.",
            "Answer the safety questions again.",
        )
    newest = service.newest(user.id)
    assert newest is not None  # the gate passed
    return newest


GateDep = Annotated[StoredAssessment, Depends(require_safety_gate)]
