"""POST /api/auth/register, /login and /logout."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from app.api.deps import AuthServiceDep, ConnectionDep, utc_now
from app.api.errors import AppError, ErrorBody
from app.api.security import COOKIE_NAME, clear_session_cookie, set_session_cookie
from app.domain.age_rule import AgeBand
from app.services.auth_service import (
    AccountLocked,
    AuthError,
    EmailInvalid,
    EmailTaken,
    InvalidCredentials,
    UnderAge,
    User,
    WeakPassword,
)

router = APIRouter(prefix="/api/auth")

# status, code, message, next_action
FAILURES: dict[type[AuthError], tuple[int, str, str, str]] = {
    UnderAge: (
        403,
        "under_18",
        "SkinWise is only for adults aged 18 and over.",
        "Ask a parent or see a doctor.",
    ),
    EmailInvalid: (
        422,
        "invalid_email",
        "That does not look like an email address.",
        "Check it and try again.",
    ),
    WeakPassword: (
        422,
        "weak_password",
        "The password must be 10 to 200 characters.",
        "Choose another password.",
    ),
    EmailTaken: (
        409,
        "email_taken",
        "That email is already used.",
        "Log in instead, or use another email.",
    ),
    InvalidCredentials: (
        401,
        "invalid_credentials",
        "The email or password is not right.",
        "Check them and try again.",
    ),
    AccountLocked: (
        429,
        "too_many_attempts",
        "Too many wrong passwords for this account.",
        "Wait 15 minutes and try again.",
    ),
}


def failure(error: AuthError) -> AppError:
    return AppError(*FAILURES[type(error)])


# Only a safety cap on the size of what is read. The service checks the real limits (254 for
# an email, 10 to 200 for a password) and gives a message the form can show.
INPUT_CAP = 1000


class RegisterRequest(BaseModel):
    email: str = Field(max_length=INPUT_CAP)
    password: str = Field(max_length=INPUT_CAP)
    age_band: AgeBand


class LoginRequest(BaseModel):
    email: str = Field(max_length=INPUT_CAP)
    password: str = Field(max_length=INPUT_CAP)


class UserResponse(BaseModel):
    email: str
    age_band: AgeBand

    @classmethod
    def of(cls, user: User) -> "UserResponse":
        return cls(email=user.email, age_band=user.age_band)


@router.post(
    "/register",
    status_code=201,
    responses={code: {"model": ErrorBody} for code in (403, 409, 422)},
)
def register(
    body: RegisterRequest,
    response: Response,
    connection: ConnectionDep,
    service: AuthServiceDep,
) -> UserResponse:
    try:
        user, token = service.register(body.email, body.password, body.age_band, utc_now())
    except AuthError as error:
        raise failure(error) from None
    connection.commit()
    set_session_cookie(response, token)
    return UserResponse.of(user)


@router.post("/login", responses={code: {"model": ErrorBody} for code in (401, 429)})
def login(
    body: LoginRequest,
    response: Response,
    connection: ConnectionDep,
    service: AuthServiceDep,
) -> UserResponse:
    try:
        user, token = service.login(body.email, body.password, utc_now())
    except AuthError as error:
        connection.commit()  # the count of wrong passwords must be saved
        raise failure(error) from None
    connection.commit()
    set_session_cookie(response, token)
    return UserResponse.of(user)


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    connection: ConnectionDep,
    service: AuthServiceDep,
) -> None:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        service.logout(token)
        connection.commit()
    clear_session_cookie(response)
