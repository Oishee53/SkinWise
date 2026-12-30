"""The agent chat (feature 26). Behind the safety gate, like every search."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.deps import (
    AiServiceDep,
    AssessmentServiceDep,
    ConnectionDep,
    CurrentUser,
    GateDep,
    LiveCheckDep,
    ReposDep,
    session_hash_of,
    utc_now,
)
from app.api.errors import error_responses
from app.api.searches import SearchOut, search_out
from app.services.agent_graph import AgentKind
from app.services.agent_service import MAX_EARLIER, AgentService
from app.services.ports import ChatLine

router = APIRouter(prefix="/api/agent")


class EarlierLine(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=600)


class AskIn(BaseModel):
    message: str = Field(max_length=500)
    # The chat is not saved: the page sends the last messages back.
    earlier: list[EarlierLine] = Field(default_factory=list, max_length=MAX_EARLIER)


class AskOut(BaseModel):
    kind: AgentKind
    text: str
    steps: list[str]
    searches: list[SearchOut]
    report_id: UUID | None
    more: int  # others that passed the same search


@router.post("/ask", responses=error_responses(401, 403, 409, 422))
def ask(
    body: AskIn,
    request: Request,
    user: CurrentUser,
    gate: GateDep,
    repos: ReposDep,
    assessments: AssessmentServiceDep,
    ai: AiServiceDep,
    live: LiveCheckDep,
    connection: ConnectionDep,
) -> AskOut:
    result = AgentService(repos, assessments, ai, utc_now(), live).ask(
        user.id,
        session_hash_of(request),
        gate,
        body.message,
        tuple(ChatLine(line.role, line.text) for line in body.earlier),
    )
    connection.commit()
    return AskOut(
        kind=result.kind,
        text=result.text,
        steps=list(result.steps),
        searches=[search_out(view) for view in result.searches],
        report_id=result.report_id,
        more=result.more,
    )
