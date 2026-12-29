"""The graphs with a scripted AI: who works at the same time, how much is sent, when it stops."""

from collections import Counter
from datetime import UTC, datetime
from threading import Barrier
from uuid import UUID, uuid4

import pytest

from app.adapters.fake_llm import FakeLlm
from app.domain.compatibility import RawNote
from app.domain.concern_fit import Needs, Wanted
from app.domain.product import Product
from app.domain.records import RoutineItem
from app.domain.routine_item_rules import ItemSource, RoutineStatus
from app.domain.routine_rules import SEARCHABLE_CATEGORIES, Category, TimeOfDay
from app.domain.safety_outcome import Exclusions
from app.reference.concern_knowledge import Need
from app.services.agent_team import advise
from app.services.ai_service import AiService
from app.services.ports import (
    CompatibilityAnswer,
    CompatibilityRequest,
    ComposeAnswer,
    ComposeRequest,
    LlmUnavailable,
    ShortlistAnswer,
    ShortlistRequest,
)
from app.services.routine_graph import CODE_PICKED, Built, build_routine
from app.services.shortlist_steps import AI_UNAVAILABLE

NOW = datetime(2026, 12, 28, tzinfo=UTC)
USER = uuid4()
NEEDS = Needs((Wanted(Need.DARK_MARKS, 10),), frozenset())
CLEANSER, CREAM, SUN, SERUM = (
    Category.CLEANSER,
    Category.MOISTURISER,
    Category.SUNSCREEN,
    Category.TARGETED,
)


class Calls:
    def __init__(self) -> None:
        self.jobs: Counter[str] = Counter()

    def add(self, user_id: UUID | None, job: str, outcome: str, now: datetime) -> None:
        self.jobs[job] += 1

    def counts_since(self, since: datetime, user_id: UUID | None = None) -> dict[str, int]:
        return dict(self.jobs)


def product(category: Category, name: str, *ingredients: str) -> Product:
    listed = ("Water", "Glycerin", *ingredients)
    return Product(uuid4(), "", name, name, category, 900, True, listed, NOW, NOW)


# In the first set the serum (vitamin C) and the cream (fragrance) can irritate together.
POOLS = {
    CLEANSER.value: [product(CLEANSER, f"Cleanser {n}") for n in range(10)],
    CREAM.value: [product(CREAM, "Scented", "Niacinamide", "Parfum"), product(CREAM, "Plain")],
    SUN.value: [product(SUN, "Sun", "Zinc Oxide")],
    SERUM.value: [
        product(SERUM, "C Serum", "Ascorbic Acid", "Niacinamide"),
        product(SERUM, "Mild Serum", "Niacinamide"),
    ],
}


class Team(FakeLlm):
    def __init__(self, *, objections: int = 0) -> None:
        self.ranked: list[ShortlistRequest] = []
        self.composed: list[ComposeRequest] = []
        self.compared: list[CompatibilityRequest] = []
        self.objections = objections

    def shortlist(self, request: ShortlistRequest) -> ShortlistAnswer:
        self.ranked.append(request)
        return super().shortlist(request)

    def compose(self, request: ComposeRequest) -> ComposeAnswer:
        self.composed.append(request)
        return super().compose(request)

    def compare(self, request: CompatibilityRequest) -> CompatibilityAnswer:
        self.compared.append(request)
        if len(self.compared) > self.objections:
            return CompatibilityAnswer(())
        return CompatibilityAnswer(
            tuple(
                RawNote(one.id, two.id, "may_irritate", name)
                for one in request.products
                for two in request.products
                for name in one.names
            )
        )


def build(llm: FakeLlm, calls: Calls | None = None, daily: int = 1000) -> Built:
    ai = AiService(calls or Calls(), llm, daily, NOW)
    return build_routine(ai, USER, {}, NEEDS, POOLS, Exclusions())


def names(built: Built) -> list[str]:
    return [p.name for p in built.picks]


def test_when_the_ai_is_down_code_builds_the_routine() -> None:
    class Down(Team):
        def _check(self) -> None:
            raise LlmUnavailable("down")

    built = build(Down())
    assert len(built.picks) == 4 and not built.ai_used
    assert built.banners == (AI_UNAVAILABLE,)


def test_specialists_past_the_limit_are_not_called() -> None:
    llm, calls = Team(), Calls()
    built = build(llm, calls, daily=3)
    assert len(llm.ranked) == calls.jobs["shortlist"] == 3
    assert llm.composed == [] and len(built.picks) == 4
    assert any("Not available now: Treatment agent" in step for step in built.steps)


def test_a_set_that_breaks_a_rule_goes_back_once_and_then_code_picks() -> None:
    class Stubborn(Team):
        def compose(self, request: ComposeRequest) -> ComposeAnswer:
            super().compose(request)
            return ComposeAnswer({"MOISTURISER": str(cream.id), "TARGETED": str(serum.id)}, None)

    # The same strong ingredient twice.
    cream, serum = product(CREAM, "AZ", "Azelaic Acid"), product(SERUM, "AZ", "Azelaic Acid")
    pools = {CREAM.value: [cream], SERUM.value: [serum, product(SERUM, "Mild", "Niacinamide")]}
    llm = Stubborn()
    built = build_routine(AiService(Calls(), llm, 99, NOW), USER, {}, NEEDS, pools, Exclusions())
    assert [request.problem is None for request in llm.composed] == [True, False]
    assert "Azelaic acid" in (llm.composed[1].problem or "")
    assert CODE_PICKED in built.banners


def test_the_changed_set_is_compared_again() -> None:
    llm = Team(objections=1)
    built = build(llm)
    assert len(llm.composed) == len(llm.compared) == 2
    assert "irritate" in (llm.composed[1].problem or "")
    assert not {"Scented", "C Serum"} <= set(names(built))
    assert not any("irritate" in note for note in built.notes.values())
    assert any("changed after that note" in step for step in built.steps)


def test_when_the_change_cannot_be_compared_the_first_set_stays_with_its_note() -> None:
    class OnlyOnce(Team):
        def compare(self, request: CompatibilityRequest) -> CompatibilityAnswer:
            if self.compared:
                raise LlmUnavailable("limit")
            return super().compare(request)

    built = build(OnlyOnce(objections=1))
    assert {"Scented", "C Serum"} <= set(names(built))
    assert any("irritate" in note for note in built.notes.values())


def test_objections_without_end_still_end() -> None:
    llm = Team(objections=99)
    assert len(build(llm).picks) == 4
    assert len(llm.compared) <= 2 and len(llm.composed) <= 3


def test_all_four_specialists_work_at_the_same_time() -> None:
    together = Barrier(4, timeout=5)  # breaks when they come one after the other

    class Waiting(Team):
        def shortlist(self, request: ShortlistRequest) -> ShortlistAnswer:
            together.wait()
            return super().shortlist(request)

    llm = Waiting()
    built = build(llm)
    assert {request.category for request in llm.ranked} == {c.value for c in SEARCHABLE_CATEGORIES}
    assert any(step.startswith("At the same time") for step in built.steps)


def test_a_whole_routine_sends_less_so_it_fits_the_free_limit() -> None:
    llm = Team()
    build(llm)
    assert max(len(request.candidates) for request in llm.ranked) == 4


IN_USE = RoutineItem(
    uuid4(),
    USER,
    ItemSource.OWN,
    CREAM,
    TimeOfDay.BOTH,
    None,
    "My cream",
    ("Water", "Niacinamide"),
    True,
    RoutineStatus.IN_USE,
    NOW,
)


@pytest.mark.parametrize(("daily", "compared"), [(1000, 1), (1, 0)])
def test_one_product_two_agents_and_the_limit_counts(daily: int, compared: int) -> None:
    llm, calls = Team(), Calls()
    ai = AiService(calls, llm, daily, NOW)
    advice = advise(ai, USER, SERUM, {}, NEEDS, POOLS[SERUM.value], [IN_USE], {})
    assert (len(llm.ranked), len(llm.compared)) == (1, compared)
    assert calls.jobs == Counter(
        {"shortlist": 1, "compare": compared} if compared else ["shortlist"]
    )
    assert advice.ai_used and len(advice.ordered) == 2


def test_the_two_agents_for_one_product_work_at_the_same_time() -> None:
    together = Barrier(2, timeout=5)

    class Waiting(Team):
        def _check(self) -> None:
            together.wait()

        def compare(self, request: CompatibilityRequest) -> CompatibilityAnswer:
            together.wait()
            return super().compare(request)

    ai = AiService(Calls(), Waiting(), 99, NOW)
    assert advise(ai, USER, SERUM, {}, NEEDS, POOLS[SERUM.value], [IN_USE], {}).ai_used


@pytest.mark.parametrize("in_use", [[], [IN_USE]], ids=["empty routine", "one in use"])
def test_with_no_call_left_at_all_the_knowledge_base_decides(in_use: list[RoutineItem]) -> None:
    llm = Team()
    ai = AiService(Calls(), llm, 0, NOW)
    advice = advise(ai, USER, SERUM, {}, NEEDS, POOLS[SERUM.value], in_use, {})
    assert len(advice.ordered) == 2 and not advice.ai_used
    assert llm.ranked == [] and llm.compared == []
