"""What the services need from storage and from the AI. Adapters implement these."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, Protocol, runtime_checkable
from uuid import UUID

from app.domain.compatibility import Compared, RawNote
from app.domain.product import Product
from app.domain.records import (
    Chat,
    ChatTurn,
    Checkin,
    Exclusion,
    ExclusionReason,
    ReactionReport,
    Recommendation,
    RoutineItem,
    SearchRun,
)
from app.domain.routine_item_rules import CheckinAnswer
from app.domain.routine_rules import Category
from app.services.assessment_service import AssessmentRepository
from app.services.profile_service import ProfileRepository


class SecondPatchTest(Exception):
    """The database refused a second PATCH_TESTING item for this user (R-ONE-01)."""


class ProductRepository(Protocol):
    def get(self, product_id: UUID) -> Product | None: ...
    def get_many(self, product_ids: Sequence[UUID]) -> dict[UUID, Product]: ...
    def in_category(self, category: Category) -> list[Product]: ...
    def search_by_name(self, query: str) -> list[Product]: ...
    def has_samples(self) -> bool: ...


class RoutineRepository(Protocol):
    def lock_user(self, user_id: UUID) -> None: ...
    def add(self, item: RoutineItem) -> None: ...
    def save(self, item: RoutineItem) -> None: ...
    def get(self, user_id: UUID, item_id: UUID) -> RoutineItem | None: ...
    def for_user(self, user_id: UUID) -> list[RoutineItem]: ...
    def delete(self, user_id: UUID, item_id: UUID) -> bool: ...
    def count_own(self, user_id: UUID) -> int: ...
    def stop(self, item: RoutineItem, now: datetime) -> RoutineItem: ...


class SearchRepository(Protocol):
    def add(self, run: SearchRun, recommendations: list[Recommendation]) -> None: ...
    def get(self, user_id: UUID, run_id: UUID) -> SearchRun | None: ...
    def newest(self, user_id: UUID) -> SearchRun | None: ...
    def recommendations(self, run_id: UUID) -> list[Recommendation]: ...
    def recommendation(self, user_id: UUID, rec_id: UUID) -> Recommendation | None: ...
    def count_since(self, user_id: UUID, since: datetime) -> int: ...


class HistoryRepository(Protocol):
    def exclusions(self, user_id: UUID) -> list[Exclusion]: ...
    def add_exclusion(
        self,
        user_id: UUID,
        product_id: UUID | None,
        normalised_name: str | None,
        reason: ExclusionReason,
        now: datetime,
    ) -> bool: ...
    def add_report(self, report: ReactionReport) -> None: ...
    def save_report(self, report: ReactionReport) -> None: ...
    def report(self, user_id: UUID, report_id: UUID) -> ReactionReport | None: ...
    def reports(self, user_id: UUID) -> list[ReactionReport]: ...
    def delete_report(self, user_id: UUID, report_id: UUID) -> None: ...
    def has_waiting_question(self, user_id: UUID) -> bool: ...


class CheckinRepository(Protocol):
    def add(self, user_id: UUID, item_id: UUID, sequence: int, due_at: datetime) -> None: ...
    def get(self, user_id: UUID, checkin_id: UUID) -> Checkin | None: ...
    def for_item(self, item_id: UUID) -> list[Checkin]: ...
    def for_user(self, user_id: UUID) -> list[Checkin]: ...
    def due(self, user_id: UUID, now: datetime) -> list[Checkin]: ...
    def answer(
        self,
        checkin_id: UUID,
        answer: CheckinAnswer,
        details: dict[str, Any] | None,
        now: datetime,
    ) -> None: ...
    def clear_details(self, checkin_id: UUID) -> None: ...
    def next_sequence(self, item_id: UUID) -> int: ...


class AiCallRepository(Protocol):
    def add(self, user_id: UUID | None, job: str, outcome: str, now: datetime) -> None: ...
    def counts_since(self, since: datetime, user_id: UUID | None = None) -> Mapping[str, int]:
        """Calls for each job: of one user, or of everybody."""
        ...


class ChatRepository(Protocol):
    def start(self, user_id: UUID, title: str, now: datetime) -> UUID: ...
    def add_turn(self, user_id: UUID, chat_id: UUID, turn: ChatTurn, now: datetime) -> bool: ...
    def for_user(self, user_id: UUID) -> list[Chat]: ...
    def get(self, user_id: UUID, chat_id: UUID) -> Chat | None: ...
    def turns(self, chat_id: UUID) -> list[ChatTurn]: ...
    def delete(self, user_id: UUID, chat_id: UUID) -> bool: ...


@dataclass(frozen=True)
class Repos:
    assessments: AssessmentRepository
    profiles: ProfileRepository
    products: ProductRepository
    routine: RoutineRepository
    searches: SearchRepository
    history: HistoryRepository
    checkins: CheckinRepository
    ai_calls: AiCallRepository
    chats: ChatRepository


# AI jobs (doc 02). Each is one call with a fixed input and a checked output.


class LlmUnavailable(Exception):
    """Time-out, error, refusal, cut-off or an invalid object. The caller falls back to code."""

    def __init__(self, job: str = "", retry_after: float | None = None) -> None:
        super().__init__(job)
        self.retry_after = retry_after  # seconds, when the AI service says how long to wait


@dataclass(frozen=True)
class ShortlistCandidate:
    id: str
    name: str
    price_bdt: int
    ingredients: tuple[str, ...]
    helps: tuple[str, ...] = ()  # from the knowledge base


@dataclass(frozen=True)
class ShortlistRequest:
    category: str
    skin: Mapping[str, str]  # skin details, goals, climate: never safety answers
    candidates: tuple[ShortlistCandidate, ...]


@dataclass(frozen=True)
class ShortlistAnswer:
    ranked_ids: tuple[str, ...]
    explanations: Mapping[str, tuple[str | None, str | None]]  # id -> reason, caution


@dataclass(frozen=True)
class ComposeRequest:
    skin: Mapping[str, str]
    top_by_category: Mapping[str, tuple[ShortlistCandidate, ...]]
    problem: str | None = None  # the rule broken by the first answer, for the one retry


@dataclass(frozen=True)
class ComposeAnswer:
    picks: Mapping[str, str]  # category -> id
    why_together: str | None


@dataclass(frozen=True)
class CompatibilityRequest:
    """Products to compare. Those in use stay; the others are the ones being suggested."""

    skin: Mapping[str, str]
    products: tuple[Compared, ...]


@dataclass(frozen=True)
class CompatibilityAnswer:
    notes: tuple[RawNote, ...]  # not trusted: domain/compatibility.py checks each one


@dataclass(frozen=True)
class ReactionReadRequest:
    message: str
    products: tuple[tuple[str, str], ...]  # routine item id, name


@dataclass(frozen=True)
class ReactionReadAnswer:
    item_id: str | None
    symptoms: tuple[str, ...]
    warning_signs: tuple[str, ...]
    onset: str | None
    strength: int | None
    eased_after_washing: bool | None
    off_topic: bool


class LlmClient(Protocol):
    def shortlist(self, request: ShortlistRequest) -> ShortlistAnswer: ...
    def compose(self, request: ComposeRequest) -> ComposeAnswer: ...
    def compare(self, request: CompatibilityRequest) -> CompatibilityAnswer: ...
    def read_reaction(self, request: ReactionReadRequest) -> ReactionReadAnswer: ...


# The agent (feature 26): the AI picks one tool at a time, code runs it.


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: Mapping[str, Any]  # JSON schema


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # JSON as the AI wrote it: not checked yet


@dataclass(frozen=True)
class AgentStep:
    call: ToolCall
    result: str


@dataclass(frozen=True)
class ChatLine:
    role: Literal["user", "assistant"]
    text: str


@dataclass(frozen=True)
class AgentRequest:
    system: str
    conversation: tuple[ChatLine, ...]
    steps: tuple[AgentStep, ...]
    tools: tuple[ToolSpec, ...]
    timeout: float
    stand_in: bool = False  # the main model is used up: the helper model takes over


@dataclass(frozen=True)
class AgentTurn:
    call: ToolCall | None
    text: str | None  # when the AI answered without a tool; both None: its call was not readable


@runtime_checkable
class AgentLlm(Protocol):
    def next_step(self, request: AgentRequest) -> AgentTurn: ...
