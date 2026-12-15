"""GET /api/me and DELETE /api/me."""

from fastapi import APIRouter, Response

from app.api.auth import UserResponse
from app.api.deps import AuthServiceDep, ConnectionDep, CurrentUser
from app.api.errors import ErrorBody
from app.api.security import clear_session_cookie

router = APIRouter(prefix="/api")


@router.get("/me", responses={401: {"model": ErrorBody}})
def get_me(user: CurrentUser) -> UserResponse:
    return UserResponse.of(user)


@router.delete("/me", status_code=204, responses={401: {"model": ErrorBody}})
def delete_me(
    response: Response,
    user: CurrentUser,
    connection: ConnectionDep,
    service: AuthServiceDep,
) -> None:
    """Removes the user and everything that belongs to them."""
    service.delete_account(user.id)
    connection.commit()
    clear_session_cookie(response)
