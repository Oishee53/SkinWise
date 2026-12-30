"""The agent chat (feature 26, D-34). Warning signs, reactions, allergies and health words are
handled here by code, before the AI. Everything else goes to the graph in agent_graph.py. Every
question is saved with its answer (feature 34), and the agent's memory is read from there.
"""

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from app.domain.agent_checks import Route, route
from app.domain.product import Product
from app.domain.records import ChatTurn
from app.domain.safety_outcome import StoredAssessment
from app.services.agent_graph import (
    ALLERGY_TEXT,
    HEALTH_TEXT,
    QUESTION_TEXT,
    REACTION_TEXT,
    AgentKind,
    AgentResult,
    Work,
    work_on,
)
from app.services.agent_tools import AgentTools
from app.services.ai_service import AiService
from app.services.assessment_service import AssessmentService
from app.services.chat_memory import recall
from app.services.live_check import LiveCheck
from app.services.ports import AgentLlm, ChatLine, Repos
from app.services.reaction_service import ReactionService
from app.services.refusal import Refused, not_found
from app.services.search_service import SearchService

MAX_MESSAGE = 500
MAX_TITLE = 80


class AgentService:
    def __init__(
        self,
        repos: Repos,
        assessments: AssessmentService,
        ai: AiService,
        now: datetime,
        live: LiveCheck | None = None,
    ) -> None:
        self._repos = repos
        self._assessments = assessments
        self._ai = ai
        self._now = now
        self._live = live

    def ask(
        self,
        user_id: UUID,
        session_hash: str,
        assessment: StoredAssessment,
        message: str,
        chat_id: UUID | None,
    ) -> tuple[AgentResult, UUID | None]:
        """The answer, and the chat it is saved in. No chat: it was deleted in the meantime."""
        text = " ".join(message.split())
        if not text or len(text) > MAX_MESSAGE:
            raise Refused(422, "message_length", "Write 1 to 500 characters.", "Shorten it.")
        result = self._answer(user_id, session_hash, assessment, text, chat_id)
        turn = ChatTurn(
            question=text,
            kind=result.kind,
            answer=result.text,
            steps=result.steps,
            search_ids=tuple(view.run.id for view in result.searches),
            more=result.more,
            report_id=result.report_id,
        )
        chats = self._repos.chats
        chat_id = chat_id or chats.start(user_id, text[:MAX_TITLE].strip(), self._now)
        return result, chat_id if chats.add_turn(user_id, chat_id, turn, self._now) else None

    def _answer(
        self,
        user_id: UUID,
        session_hash: str,
        assessment: StoredAssessment,
        text: str,
        chat_id: UUID | None,
    ) -> AgentResult:
        reactions = ReactionService(self._repos, self._assessments, self._ai, self._now)
        where = route(text)
        if where is Route.WARNING_SIGN:
            report = reactions.report_message(user_id, session_hash, text).report
            return AgentResult(
                AgentKind.SAFETY_QUESTION, QUESTION_TEXT, report_id=report.id if report else None
            )
        if where is Route.REACTION:
            return AgentResult(AgentKind.REACTION, REACTION_TEXT)
        if where is Route.ALLERGY:
            return AgentResult(AgentKind.ALLERGY, ALLERGY_TEXT)
        if where is Route.HEALTH:
            return AgentResult(AgentKind.HEALTH, HEALTH_TEXT)
        # After the warning signs: those count in whatever chat they are typed.
        if chat_id and self._repos.chats.get(user_id, chat_id) is None:
            raise not_found("That chat")
        llm = self._ai.llm
        if not isinstance(llm, AgentLlm):
            raise Refused(
                409, "agent_not_available", "The agent is not available.", "Use the product search."
            )
        if self._repos.profiles.get(user_id) is None:
            raise Refused(
                409, "profile_required", "Please fill in your profile first.", "Open your profile."
            )
        searches = SearchService(self._repos, self._ai, self._now, self._live)

        def shown_in(turn: ChatTurn) -> list[Product]:
            views = [searches.get(user_id, id_) for id_ in turn.search_ids]
            return [
                view.products[rec.product_id]
                for view in views
                for rec in view.recommendations
                if rec.product_id in view.products
            ]

        memory = recall(self._repos.chats.turns(chat_id) if chat_id else (), shown_in)
        conversation = (*memory.lines, ChatLine("user", text))
        tools = AgentTools(
            self._repos,
            searches,
            user_id,
            assessment,
            memory.shown,
            self._live,
            (*memory.asked, text),
        )
        result = work_on(Work(llm, self._ai, user_id, assessment, conversation, tools, searches))
        if result.kind is AgentKind.SAFETY_QUESTION:
            return replace(result, report_id=reactions.ask_emergency(user_id, text).id)
        return result
