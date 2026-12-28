"""A whole routine as a graph (features 5, 28, 29): one specialist agent for each category at the
same time, the routine agent picks one of each, the fixed rules check the set, and the
compatibility agent compares it. A broken rule or an objection goes back; the new set is compared
again. When the AI has no usable answer, code picks (D-15).

    share_out -> specialists (same time) -> collect -> routine_agent -> rules -> compatibility
"""

import operator
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Annotated, Protocol, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from app.domain.ai_checks import RankedPick
from app.domain.compatibility import CompatNote, checked_notes
from app.domain.concern_fit import Needs, fit_of, used_twice
from app.domain.product import Product
from app.domain.product_filters import apply_preferences
from app.domain.routine_composer import best_compatible, routine_problems
from app.domain.routine_item_rules import PLAN_ORDER
from app.domain.routine_rules import SEARCHABLE_CATEGORIES, Category
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import Exclusions
from app.services.agent_team import (
    compare_step,
    goals_in_words,
    notes_by_product,
    notes_with_own,
)
from app.services.ai_service import COMPARE, SHORTLIST, AiService, attempt
from app.services.ports import ShortlistAnswer
from app.services.shortlist_steps import (
    AI_UNAVAILABLE,
    ROUTINE_CANDIDATES,
    ROUTINE_INGREDIENTS_SENT,
    compare_call,
    compared_product,
    compose,
    in_agents_order,
    pool_for_ai,
    specialist_call,
)

CODE_PICKED = "Chosen without the AI: the products that fit your goals best and fit together."
EMPTY = "No product in this category passed your checks."
FIRST_TRIES = 2  # of the routine agent, before code picks
COMPARISONS = 2  # the first set, and one changed set
STEP_LIMIT = 20  # LangGraph stops here, whatever our own counters say
_AGENTS = {
    Category.CLEANSER: "Cleanser agent",
    Category.MOISTURISER: "Moisturiser agent",
    Category.SUNSCREEN: "Sunscreen agent",
    Category.TARGETED: "Treatment agent",
}


@dataclass(frozen=True)
class Built:
    picks: list[Product]  # in plan order: cleanser, moisturiser, sunscreen, targeted
    reasons: dict[UUID, RankedPick]
    empty: dict[str, str]
    banners: tuple[str, ...]
    ai_used: bool
    why_together: str | None
    notes: dict[UUID, str] = field(default_factory=dict)
    steps: tuple[str, ...] = ()


@dataclass(frozen=True)
class _Set:
    """One possible routine."""

    plan: list[Product]
    why: str | None = None
    by_code: bool = False
    empty: dict[str, str] = field(default_factory=dict)
    notes: list[CompatNote] | None = None  # None: not compared

    @property
    def objections(self) -> list[CompatNote]:
        return [note for note in self.notes or () if note.serious]


@dataclass(frozen=True)
class _Work:
    """What every node may read. It is not part of the state, so nothing of it is ever stored."""

    ai: AiService
    user_id: UUID
    skin: dict[str, str]
    needs: Needs
    pools: Mapping[str, list[Product]]  # only categories with products
    shown: Mapping[str, list[Product]]
    exclusions: Exclusions
    room: int  # how many specialists the limits allow


class _State(TypedDict, total=False):
    answers: Annotated[dict[str, ShortlistAnswer | None], operator.or_]
    steps: Annotated[list[str], operator.add]
    ordered: dict[str, list[Product]]
    reasons: dict[UUID, RankedPick]
    specialists_worked: bool
    tries_left: int
    problem: str | None  # what the routine agent must repair
    draft: _Set | None
    best: _Set | None  # the set with the fewest objections so far
    comparisons: int


def _in_plan_order(picks: Mapping[Category, Product]) -> list[Product]:
    return [picks[c] for c in PLAN_ORDER if c in picks]


def _share_out(state: _State, runtime: Runtime[_Work]) -> list[str]:
    work = runtime.context
    return [_node_of(Category(c)) for c in list(work.shown)[: work.room]] or ["collect"]


def _node_of(category: Category) -> str:
    return _AGENTS[category].lower().replace(" ", "_")


class _Node(Protocol):
    def __call__(self, state: _State, runtime: Runtime[_Work]) -> _State: ...


def _specialist(category: str) -> _Node:
    def work_on(state: _State, runtime: Runtime[_Work]) -> _State:
        work = runtime.context
        shown = work.shown[category]
        call = specialist_call(
            work.ai, category, work.skin, work.needs, shown, ROUTINE_INGREDIENTS_SENT
        )
        return {"answers": {category: attempt(call)}}

    return work_on


def _collect(state: _State, runtime: Runtime[_Work]) -> _State:
    work = runtime.context
    answers = state.get("answers", {})
    for answer in answers.values():
        work.ai.record(work.user_id, SHORTLIST, answer is not None)
    ranked = {
        c: in_agents_order(answers.get(c), work.shown[c], pool, work.needs)
        for c, pool in work.pools.items()
    }
    worked = [_AGENTS[Category(c)] for c, r in ranked.items() if r.ai_used]
    missing = [_AGENTS[Category(c)] for c, r in ranked.items() if not r.ai_used]
    total = sum(map(len, work.pools.values()))
    steps = [f"Knowledge base: ordered {total} products for {goals_in_words(work.needs)}"]
    if worked:
        steps.append(f"At the same time: {', '.join(worked)}")
    if missing:
        steps.append(f"Not available now: {', '.join(missing)}; the knowledge base decided")
    return {
        "ordered": {c: apply_preferences(r.ordered, work.exclusions) for c, r in ranked.items()},
        "reasons": {pid: pick for r in ranked.values() for pid, pick in r.picks.items()},
        "specialists_worked": bool(worked),
        "tries_left": FIRST_TRIES,
        "steps": steps,
    }


def _routine_agent(state: _State, runtime: Runtime[_Work]) -> _State:
    work, ordered = runtime.context, state["ordered"]
    left = state["tries_left"] - 1
    answer = compose(work.ai, work.user_id, work.skin, work.needs, ordered, state.get("problem"))
    if answer is None:
        return {"draft": None, "tries_left": 0}
    ids, why = answer
    by_id = {str(p.id): p for pool in ordered.values() for p in pool[:3]}
    plan = _in_plan_order({Category(c): by_id[id_] for c, id_ in ids.items()})
    return {"draft": _Set(plan, why), "tries_left": left}


def _rules(state: _State) -> _State:
    draft = state.get("draft")
    if draft is None:
        return {}
    broken = [REGISTERED[rule_id].message for rule_id in routine_problems(draft.plan)]
    broken += [f"Two products have {name}: one is enough." for name in used_twice(draft.plan)]
    return {"draft": None, "problem": " ".join(broken)} if broken else {}


def _after_rules(state: _State) -> str:
    if state.get("draft"):
        return "compatibility_agent"
    if state["tries_left"] > 0:
        return "routine_agent"
    return "finish" if state.get("best") else "code_picks"


def _code_picks(state: _State, runtime: Runtime[_Work]) -> _State:
    ordered, needs = state["ordered"], runtime.context.needs
    scores = {p.id: fit_of(p, needs).score for pool in ordered.values() for p in pool}
    code = best_compatible({Category(c): pool for c, pool in ordered.items()}, scores)
    empty = {c.value: reason for c, reason in code.empty.items()}
    first = not state.get("best")
    steps = ["Routine agent: no usable answer, so fixed code picked the set"] if first else []
    return {"draft": _Set(_in_plan_order(code.picks), None, True, empty), "steps": steps}


def _compatibility_agent(state: _State, runtime: Runtime[_Work]) -> _State:
    work, draft, best = runtime.context, state["draft"], state.get("best")
    assert draft is not None  # the edges only lead here with a set
    compared = [compared_product(p) for p in draft.plan]
    notes: list[CompatNote] | None = None
    if len(draft.plan) > 1 and (state["specialists_worked"] or not draft.by_code):
        call = compare_call(work.ai, work.skin, compared, frozenset())
        answer = work.ai.run_one(work.user_id, COMPARE, call)
        notes = None if answer is None else checked_notes(answer.notes, compared)
    draft = replace(draft, notes=notes)
    steps = [compare_step(notes, "each other")]
    if best is None:
        best = draft
    # Not compared is not the same as "nothing to note": then the first set stays, with its note.
    elif notes is not None and len(draft.objections) < len(best.objections):
        best = draft
        steps.append("The set was changed after that note")
    else:
        steps.append("The changed set was not better, so the note stays")
    ordered = state["ordered"]
    against = {note.id for note in draft.objections}
    return {
        "best": best,
        "draft": None,
        "comparisons": state.get("comparisons", 0) + 1,
        "problem": " ".join(note.text for note in draft.objections) or None,
        "tries_left": 1,
        # The next set is made without the products objected to, unless nothing else is left.
        "ordered": {
            c: [p for p in pool if str(p.id) not in against] or pool for c, pool in ordered.items()
        },
        "steps": steps,
    }


def _after_comparison(state: _State) -> str:
    best = state["best"]
    assert best is not None
    if not best.objections or state["comparisons"] >= COMPARISONS:
        return "finish"
    return "code_picks" if best.by_code else "routine_agent"


def _finish(state: _State) -> _State:
    best = state["best"]
    if best is None or not best.plan:
        return {}
    return {"steps": [f"Fixed rules: checked the {len(best.plan)} products together, no clash"]}


def _routine_graph() -> CompiledStateGraph[_State, _Work, _State, _State]:
    graph = StateGraph(_State, context_schema=_Work)
    specialists = [_node_of(category) for category in SEARCHABLE_CATEGORIES]
    for category, node in zip(SEARCHABLE_CATEGORIES, specialists, strict=True):
        graph.add_node(node, _specialist(category.value))
        graph.add_edge(node, "collect")
    graph.add_node("collect", _collect)
    graph.add_node("routine_agent", _routine_agent)
    graph.add_node("rules", _rules)
    graph.add_node("code_picks", _code_picks)
    graph.add_node("compatibility_agent", _compatibility_agent)
    graph.add_node("finish", _finish)
    # All specialists start in the same step, so LangGraph runs them at the same time.
    graph.add_conditional_edges(START, _share_out, [*specialists, "collect"])
    graph.add_edge("collect", "routine_agent")
    graph.add_edge("routine_agent", "rules")
    graph.add_conditional_edges(
        "rules", _after_rules, ["compatibility_agent", "routine_agent", "code_picks", "finish"]
    )
    graph.add_edge("code_picks", "compatibility_agent")
    graph.add_conditional_edges(
        "compatibility_agent", _after_comparison, ["routine_agent", "code_picks", "finish"]
    )
    graph.add_edge("finish", END)
    return graph.compile()


ROUTINE_GRAPH = _routine_graph()


def build_routine(
    ai: AiService,
    user_id: UUID,
    skin: dict[str, str],
    needs: Needs,
    pools: Mapping[str, list[Product]],
    exclusions: Exclusions,
) -> Built:
    """`pools` are already filtered and in the knowledge base order."""
    empty = {c: EMPTY for c, pool in pools.items() if not pool}
    filled = {c: pool for c, pool in pools.items() if pool}
    if not filled:
        return Built([], {}, empty, (), False, None)
    shown = {c: pool_for_ai(pool, ROUTINE_CANDIDATES) for c, pool in filled.items()}
    room = ai.allowed(user_id, len(shown), SHORTLIST)
    work = _Work(ai, user_id, skin, needs, filled, shown, exclusions, room)
    done = ROUTINE_GRAPH.invoke({}, {"recursion_limit": STEP_LIMIT}, context=work)
    best: _Set = done["best"]
    worked: bool = done["specialists_worked"]
    banners = [] if worked else [AI_UNAVAILABLE]
    if worked and best.by_code:
        banners.append(CODE_PICKED)
    notes = notes_with_own(best.notes, [compared_product(p) for p in best.plan])
    return Built(
        best.plan,
        done["reasons"],
        empty | best.empty,
        tuple(banners),
        worked or not best.by_code,
        best.why,
        notes_by_product(notes),
        tuple(done["steps"]),
    )
