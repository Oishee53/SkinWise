"""Stored records of features B to D: plain data, no database or HTTP code."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.domain.concern_fit import Match
from app.domain.routine_item_rules import CheckinAnswer, ItemSource, RoutineStatus
from app.domain.routine_rules import Category, TimeOfDay


@dataclass(frozen=True)
class RoutineItem:
    id: UUID
    user_id: UUID
    source: ItemSource
    category: Category
    time_of_day: TimeOfDay
    product_id: UUID | None
    typed_name: str | None
    ingredient_names: tuple[str, ...]  # readable list, or the recognised part of a partial one
    ingredients_readable: bool
    status: RoutineStatus
    created_at: datetime
    replaces_item_id: UUID | None = None
    plan_id: UUID | None = None
    plan_order: int | None = None
    patch_started_at: datetime | None = None
    in_use_since: datetime | None = None
    stopped_at: datetime | None = None


class SearchMode(StrEnum):
    REPLACE = "REPLACE"
    SCRATCH = "SCRATCH"


class SearchStatus(StrEnum):
    DONE = "DONE"
    NO_MATCH = "NO_MATCH"
    FAILED = "FAILED"


@dataclass(frozen=True)
class Recommendation:
    id: UUID
    search_run_id: UUID
    product_id: UUID
    category: Category
    rank: int
    reason: str
    reason_is_ai: bool
    cautions: tuple[str, ...]
    ai_caution: str | None = None
    time_of_day: TimeOfDay | None = None
    in_plan: bool = False
    matches: tuple[Match, ...] = ()  # which ingredient helps with which concern
    compatibility: str | None = None  # next to the other products


@dataclass(frozen=True)
class SearchRun:
    id: UUID
    user_id: UUID
    mode: SearchMode
    category: Category | None
    replaces_item_id: UUID | None
    assessment_id: UUID
    profile_version: int
    status: SearchStatus
    failure_reason: str | None
    ai_used: bool
    banners: tuple[str, ...]
    created_at: datetime
    compose_reason: str | None = None
    empty_slots: dict[str, str] = field(default_factory=dict)
    agent_steps: tuple[str, ...] = ()  # what each agent and the fixed rules did


class ExclusionReason(StrEnum):
    USER_CHOSE = "USER_CHOSE"
    STOPPED = "STOPPED"
    RED_FLAG = "RED_FLAG"


@dataclass(frozen=True)
class Exclusion:
    id: UUID
    user_id: UUID
    product_id: UUID | None
    normalised_name: str | None
    reason: ExclusionReason
    created_at: datetime


@dataclass(frozen=True)
class ReactionReport:
    id: UUID
    user_id: UUID
    message: str | None
    routine_item_id: UUID | None
    product_id: UUID | None
    normalised_name: str | None
    product_label: str | None
    earlier_status: RoutineStatus | None
    symptoms: tuple[str, ...]
    onset: str | None
    strength: int | None
    eased_after_washing: bool | None
    red_flag: bool
    red_flag_rule_id: str | None
    question_waiting: bool
    waiting_signs: tuple[str, ...]
    read_by: str  # PICK, AI, KEYWORD or NONE
    created_at: datetime


@dataclass(frozen=True)
class Checkin:
    id: UUID
    user_id: UUID
    routine_item_id: UUID
    sequence: int
    due_at: datetime
    answered_at: datetime | None = None
    answer: CheckinAnswer | None = None
    details: dict[str, Any] | None = None


@dataclass(frozen=True)
class Chat:
    id: UUID
    title: str
    used_at: datetime


@dataclass(frozen=True)
class ChatTurn:
    """One question of a chat and its answer. The question can hold health details."""

    question: str
    kind: str
    answer: str
    steps: tuple[str, ...] = ()
    search_ids: tuple[UUID, ...] = ()  # the products shown under it
    more: int = 0
    report_id: UUID | None = None
