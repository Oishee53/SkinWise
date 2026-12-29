"""The agent chat (feature 26, D-34). Warning signs, reactions, allergies and health words are
handled here by code, before the AI. Everything else goes to the graph in agent_graph.py. The chat
is not saved; only the number of AI calls is.
"""

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from app.domain.agent_checks import Route, route
from app.domain.how_to_use import HOW_TO_START
from app.domain.ingredient_answer import INGREDIENT_START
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
from app.services.live_check import LiveCheck
from app.services.ports import AgentLlm, ChatLine, Repos
from app.services.reaction_service import ReactionService
from app.services.refusal import Refused
from app.services.search_service import SearchService

MAX_MESSAGE = 500
MAX_EARLIER = 4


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
        earlier: tuple[ChatLine, ...],
    ) -> AgentResult:
        text = " ".join(message.split())
        if not text or len(text) > MAX_MESSAGE:
            raise Refused(422, "message_length", "Write 1 to 500 characters.", "Shorten it.")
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
        llm = self._ai.llm
        if not isinstance(llm, AgentLlm):
            raise Refused(
                409, "agent_not_available", "The agent is not available.", "Use the product search."
            )
        if self._repos.profiles.get(user_id) is None:
            raise Refused(
                409, "profile_required", "Please fill in your profile first.", "Open your profile."
            )
        remembered = tuple(
            line
            for line in earlier
            if route(line.text) is Route.AGENT
            and not line.text.startswith((HOW_TO_START, INGREDIENT_START))
        )
        conversation = (*remembered[-MAX_EARLIER:], ChatLine("user", text))
        searches = SearchService(self._repos, self._ai, self._now, self._live)
        tools = AgentTools(
            self._repos,
            searches,
            user_id,
            assessment,
            [line.text for line in remembered],
            self._live,
        )
        result = work_on(Work(llm, self._ai, user_id, assessment, conversation, tools, searches))
        if result.kind is AgentKind.SAFETY_QUESTION:
            return replace(result, report_id=reactions.ask_emergency(user_id, text).id)
        return result
