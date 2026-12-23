"""Helpers for the browser tests. This router exists only when ENABLE_TEST_TOOLS is true."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.adapters.db.assessment_repository import SqlAssessmentRepository
from app.adapters.db.checkin_repository import SqlCheckinRepository
from app.adapters.db.history_repository import SqlHistoryRepository
from app.adapters.db.routine_repository import SqlRoutineRepository
from app.adapters.fake_llm import FakeLlm
from app.api.deps import ConnectionDep, CurrentUser

router = APIRouter(prefix="/api/test-tools")


class AgeDataRequest(BaseModel):
    days: int = Field(ge=1, le=3650)
    # "assessments" keeps the slice 2 behaviour; "all" also moves routine, check-in and
    # reaction dates, to test patch tests and check-ins without waiting.
    scope: str = Field(default="assessments", pattern="^(assessments|all)$")


@router.post("/age-data", status_code=204)
def age_data(body: AgeDataRequest, user: CurrentUser, connection: ConnectionDep) -> None:
    """Moves the logged-in user's saved dates back in time."""
    SqlAssessmentRepository(connection).age(user.id, body.days)
    if body.scope == "all":
        SqlRoutineRepository(connection).age(user.id, body.days)
        SqlCheckinRepository(connection).age(user.id, body.days)
        SqlHistoryRepository(connection).age(user.id, body.days)
    connection.commit()


class AiModeRequest(BaseModel):
    down: bool


@router.post("/ai-mode", status_code=204)
def ai_mode(body: AiModeRequest, user: CurrentUser) -> None:
    """Switches the fake AI off and on, to show the code fallbacks (journey J8)."""
    FakeLlm.set_down(body.down)
