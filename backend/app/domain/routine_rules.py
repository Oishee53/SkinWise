"""The routine check: every routine compatibility rule (doc 05), as pure functions.

The caller decides which items count (doc 05, "Which items a check counts") and passes them in.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import product as pairs

from app.domain.ingredient_lists import ACIDS, DRYING, STRONG_ACTIVES
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import IngredientTag

_T = IngredientTag


class Category(StrEnum):
    CLEANSER = "CLEANSER"
    MOISTURISER = "MOISTURISER"
    SUNSCREEN = "SUNSCREEN"
    TARGETED = "TARGETED"
    OTHER = "OTHER"


class TimeOfDay(StrEnum):
    MORNING = "MORNING"
    EVENING = "EVENING"
    BOTH = "BOTH"


SEARCHABLE_CATEGORIES = (
    Category.CLEANSER,
    Category.MOISTURISER,
    Category.SUNSCREEN,
    Category.TARGETED,
)


@dataclass(frozen=True)
class RoutineEntry:
    id: str
    label: str
    category: Category
    time_of_day: TimeOfDay
    tags: frozenset[IngredientTag]
    known: bool  # a readable full list; recognised tags of a partial list still count


@dataclass(frozen=True)
class Finding:
    rule_ids: tuple[str, ...]
    item_ids: tuple[str, ...]
    reasons: tuple[str, ...]
    blocking: bool


@dataclass(frozen=True)
class RoutineCheck:
    findings: tuple[Finding, ...]
    unknown_item_ids: tuple[str, ...]
    strong_active_allowed: bool  # R-UNK-01
    offer_scratch: bool
    is_empty: bool


_Raw = tuple[str, frozenset[str]]  # rule id, item ids


def _slots(time: TimeOfDay) -> frozenset[str]:
    if time is TimeOfDay.BOTH:
        return frozenset({"M", "E"})
    return frozenset({"M" if time is TimeOfDay.MORNING else "E"})


def _with(entries: Sequence[RoutineEntry], tags: Iterable[IngredientTag]) -> list[RoutineEntry]:
    wanted = frozenset(tags)
    return [entry for entry in entries if entry.tags & wanted]


def _clashes(entries: Sequence[RoutineEntry]) -> set[_Raw]:
    found: set[_Raw] = set()
    retinoids = _with(entries, {_T.RETINOID})
    for r, a in pairs(retinoids, _with(entries, ACIDS)):
        found.add(("R-CLASH-01", frozenset({r.id, a.id})))
    for v, r in pairs(_with(entries, {_T.VITAMIN_C}), retinoids):
        if not (v.time_of_day is TimeOfDay.MORNING and r.time_of_day is TimeOfDay.EVENING):
            found.add(("R-CLASH-02", frozenset({v.id, r.id})))
    for b, r in pairs(_with(entries, {_T.BENZOYL_PEROXIDE}), retinoids):
        if _slots(b.time_of_day) & _slots(r.time_of_day):
            found.add(("R-CLASH-03", frozenset({b.id, r.id})))
    return found


def _load(entries: Sequence[RoutineEntry]) -> set[_Raw]:
    found: set[_Raw] = set()
    for slot in ("M", "E"):
        active = [e for e in entries if slot in _slots(e.time_of_day) and e.tags & STRONG_ACTIVES]
        if sum(len(e.tags & STRONG_ACTIVES) for e in active) > 1:
            found.add(("R-LOAD-01", frozenset(e.id for e in active)))
    return found


def _requirements(entries: Sequence[RoutineEntry]) -> set[_Raw]:
    found: set[_Raw] = set()
    drying = _with(entries, DRYING)
    if drying and not any(e.category is Category.MOISTURISER for e in entries):
        found.add(("R-BAL-01", frozenset(e.id for e in drying)))
    needs_sun = _with(entries, ACIDS | {_T.RETINOID})
    has_morning_sun = any(
        e.category is Category.SUNSCREEN and "M" in _slots(e.time_of_day) for e in entries
    )
    if needs_sun and not has_morning_sun:
        found.add(("R-SUN-01", frozenset(e.id for e in needs_sun)))
    return found


def raw_findings(entries: Sequence[RoutineEntry]) -> set[_Raw]:
    return _clashes(entries) | _load(entries) | _requirements(entries)


def _group(raw: set[_Raw], order: dict[str, int]) -> tuple[Finding, ...]:
    grouped: dict[frozenset[str], list[str]] = {}
    for rule_id, items in raw:
        grouped.setdefault(items, []).append(rule_id)
    findings = []
    for items, rule_ids in grouped.items():
        ids = tuple(sorted(set(rule_ids)))
        findings.append(
            Finding(
                rule_ids=ids,
                item_ids=tuple(sorted(items, key=order.__getitem__)),
                reasons=tuple(REGISTERED[rule_id].message for rule_id in ids),
                blocking=any(REGISTERED[rule_id].blocking for rule_id in ids),
            )
        )
    return tuple(sorted(findings, key=lambda f: (min(order[i] for i in f.item_ids), f.rule_ids)))


def check_routine(entries: Sequence[RoutineEntry]) -> RoutineCheck:
    if not entries:
        return RoutineCheck((), (), True, False, True)
    order = {entry.id: position for position, entry in enumerate(entries)}
    findings = _group(raw_findings(entries), order)
    unknown = tuple(entry.id for entry in entries if not entry.known)
    return RoutineCheck(
        findings=findings,
        unknown_item_ids=unknown,
        strong_active_allowed=not unknown,
        offer_scratch=any(finding.blocking for finding in findings),
        is_empty=False,
    )


def added_findings(kept: Sequence[RoutineEntry], candidate: RoutineEntry) -> tuple[str, ...]:
    """Rule ids of the breaks the candidate adds to the kept routine.

    A break the kept routine already has does not count against the candidate.
    """
    before = raw_findings(kept)
    after = raw_findings([*kept, candidate])
    added = {rule_id for rule_id, items in after - before if candidate.id in items}
    return tuple(sorted(added))


def breaks_unknown_rule(kept: Sequence[RoutineEntry], candidate: RoutineEntry) -> bool:
    """R-UNK-01: with an unknown kept product, no candidate with a strong active."""
    return any(not entry.known for entry in kept) and bool(candidate.tags & STRONG_ACTIVES)
