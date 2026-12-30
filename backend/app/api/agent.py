"""The agent chat (feature 26) and the saved chats (feature 34). Asking is behind the safety gate,
like every search. Reading an old chat is not: nothing in it can be chosen without the gate."""

from datetime import datetime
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
from app.services.agent_service import AgentService
from app.services.refusal import not_found
from app.services.search_service import SearchService

router = APIRouter(prefix="/api/agent")


class AskIn(BaseModel):
    message: str = Field(max_length=500)
    chat_id: UUID | None = None  # none: a new chat


class AskOut(BaseModel):
    kind: AgentKind
    text: str
    steps: list[str]
    searches: list[SearchOut]
    report_id: UUID | None
    more: int  # others that passed the same search
    chat_id: UUID | None  # none: the chat was deleted in the meantime


class ChatOut(BaseModel):
    id: UUID
    title: str
    used_at: datetime


class TurnOut(BaseModel):
    question: str
    reply: AskOut


class OpenChatOut(ChatOut):
    turns: list[TurnOut]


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
    result, chat_id = AgentService(repos, assessments, ai, utc_now(), live).ask(
        user.id,
        session_hash_of(request),
        gate,
        body.message,
        body.chat_id,
    )
    connection.commit()
    return AskOut(
        kind=result.kind,
        text=result.text,
        steps=list(result.steps),
        searches=[search_out(view) for view in result.searches],
        report_id=result.report_id,
        more=result.more,
        chat_id=chat_id,
    )


@router.get("/chats", responses=error_responses(401))
def list_chats(user: CurrentUser, repos: ReposDep) -> list[ChatOut]:
    """The one used last comes first."""
    return [ChatOut(**vars(chat)) for chat in repos.chats.for_user(user.id)]


@router.get("/chats/{chat_id}", responses=error_responses(401, 404))
def open_chat(chat_id: UUID, user: CurrentUser, repos: ReposDep, ai: AiServiceDep) -> OpenChatOut:
    chat = repos.chats.get(user.id, chat_id)
    if chat is None:
        raise not_found("That chat")
    searches = SearchService(repos, ai, utc_now())
    turns = [
        TurnOut(
            question=turn.question,
            reply=AskOut(
                kind=AgentKind(turn.kind),
                text=turn.answer,
                steps=list(turn.steps),
                searches=[search_out(searches.get(user.id, id_)) for id_ in turn.search_ids],
                report_id=turn.report_id,
                more=turn.more,
                chat_id=chat_id,
            ),
        )
        for turn in repos.chats.turns(chat_id)
    ]
    return OpenChatOut(**vars(chat), turns=turns)


@router.delete("/chats/{chat_id}", status_code=204, responses=error_responses(401, 404))
def delete_chat(
    chat_id: UUID, user: CurrentUser, repos: ReposDep, connection: ConnectionDep
) -> None:
    """Reaction reports, the routine and the avoid list stay."""
    if not repos.chats.delete(user.id, chat_id):
        raise not_found("That chat")
    connection.commit()
