"""Helpers for the browser tests. This router exists only when ENABLE_TEST_TOOLS is true."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.adapters.db.assessment_repository import SqlAssessmentRepository
from app.api.deps import ConnectionDep, CurrentUser

router = APIRouter(prefix="/api/test-tools")


class AgeDataRequest(BaseModel):
    days: int = Field(ge=1, le=3650)


@router.post("/age-data", status_code=204)
def age_data(body: AgeDataRequest, user: CurrentUser, connection: ConnectionDep) -> None:
    """Moves the logged-in user's saved safety checks back in time, to test the 30-day rule."""
    SqlAssessmentRepository(connection).age(user.id, body.days)
    connection.commit()
