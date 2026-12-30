"""Questions about one ingredient (feature 30): what it helps with, whether the user's own answers
rule it out, what it does not go with and how to start. Fixed text from our lists and rules; the AI
never sees it, because a "no" follows from a safety answer (D-05). DRAFT rules, like all others.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from difflib import get_close_matches
from itertools import groupby

from app.domain.concern_fit import EVIDENCE_WORD, NEED_WORDS, Needs, known_in
from app.domain.current_product_warnings import ASK, why_avoided
from app.domain.how_to_use import NO_RULE
from app.domain.ingredient_explainer import find_info
from app.domain.ingredient_lists import ACIDS
from app.domain.ingredient_matcher import avoid_hits, is_recognised_avoid_entry, tags_for
from app.domain.ingredient_parser import name_variants, normalise_name
from app.domain.routine_composer import time_of_day
from app.domain.routine_rules import (
    Category,
    RoutineEntry,
    TimeOfDay,
    breaks_unknown_rule,
    raw_findings,
)
from app.domain.rule_registry import REGISTERED
from app.domain.safety_answers import HealthAnswers
from app.domain.safety_outcome import IngredientTag
from app.reference.concern_knowledge import KNOWLEDGE, LESS_SUITED, Known, Need

INGREDIENT_START = "This is what our checks say about "  # also how such an answer is recognised
LIST_START = "This is what the ingredient list says about "
PACK_DECIDES = "This is the list on the shop's page. The pack decides: a recipe can change."
WITH_SHOWN = "We found no rule against using it with the products shown last."
NOT_A_DOCTOR = "This comes from fixed rules, not a doctor."
SUNSCREEN_FIRST = (
    "Your routine has no morning sunscreen yet. Choose one first: until then we show no product "
    "with this ingredient."
)
SHOWN_HELPS = 4
# What people type, and the label name that carries its tags.
_ALSO = {
    "vitamin c": "ascorbic acid",
    "vit c": "ascorbic acid",
    "vitamin c derivative": "ascorbyl glucoside",
    "vitamin a": "retinol",
    "retinoid": "retinol",
    "retinoids": "retinol",
    "vitamin b3": "niacinamide",
    "bha": "salicylic acid",
    "bpo": "benzoyl peroxide",
}
_MEDICINES = frozenset(
    {"tretinoin", "retinoic acid", "isotretinoin", "adapalene", "tazarotene", "trifarotene"}
)


@dataclass(frozen=True)
class Named:
    name: str  # what the user reads
    label: str  # as on a label, normalised
    tags: frozenset[IngredientTag]
    entry: Known | None  # what the knowledge base says
    does: str | None  # the explanation table, for what the knowledge base does not have


@dataclass(frozen=True)
class Beside:
    """A product or ingredient it would be used next to."""

    label: str
    category: Category
    tags: frozenset[IngredientTag]
    names: tuple[str, ...] = ()
    known: bool = True
    time: TimeOfDay | None = None  # None: when our rules would use it


_BY_NAME: dict[str, Known] = {}
for _one in KNOWLEDGE:
    for _variant in name_variants(_one.name):
        _BY_NAME.setdefault(_variant, _one)


def _known(typed: str, label: str) -> Known | None:
    if typed in _BY_NAME:
        return _BY_NAME[typed]
    titled = (entry for entry in KNOWLEDGE if entry.title and entry.title.search(typed))
    return next(iter(known_in(label)), None) or next(titled, None)


def name_ingredient(typed: str) -> Named | None:
    """None: we know nothing about it, and nothing is guessed."""
    text = normalise_name(typed)
    if not text:
        return None
    label = _ALSO.get(text, text)
    entry, info = _known(text, label), find_info(label)
    tags = tags_for(label)
    if entry:
        own = normalise_name(entry.name)
        tags |= tags_for(entry.name) | tags_for(_ALSO.get(own, own))
    if entry is None and info is None and not tags:
        return None
    name = entry.name if entry else info.name if info else label.capitalize()
    return Named(name, label, tags, entry, info.does if info else None)


def names_it(text: str, ingredient: str) -> bool:
    """Whether the user's words name this ingredient, also misspelled or by another name."""
    words = normalise_name(text).split()
    if any(get_close_matches(part, words, 1, 0.75) for part in normalise_name(ingredient).split()):
        return True
    known = name_ingredient(ingredient)
    groups = (" ".join(words[i : i + n]) for n in (1, 2, 3) for i in range(len(words)))
    return known is not None and any(
        (named := name_ingredient(group)) and named.name == known.name for group in groups
    )


def reasons_against(
    item: Named, health: HealthAnswers | None, avoid_texts: Sequence[str]
) -> tuple[str, ...]:
    """Why the user should not start it now. Empty: nothing we know of rules it out."""
    if item.label in _MEDICINES:
        return (f"{item.name} is a medicine: only a doctor can decide about it.",)
    if IngredientTag.HYDROQUINONE in item.tags:
        return (f"SkinWise never suggests {item.name.lower()}.",)
    if health is None:
        return ("We could not read your safety check. Please do it again.",)
    reasons = [
        f"{start} {item.name} is usually avoided then." for start in why_avoided(health, item.tags)
    ]
    if avoid_hits(avoid_texts, (item.label, item.name)):
        reasons.append(f"{item.name} is on your avoid list.")
    return tuple(dict.fromkeys(reasons))


def goal_of(item: Named, needs: Needs) -> Need | None:
    """What the user most likely wants it for."""
    if item.entry is None:
        return None
    wanted = (w.need for w in needs.wanted if w.need in item.entry.helps)
    return next(wanted, max(item.entry.helps, key=item.entry.helps.__getitem__))


def options_for(
    item: Named, needs: Needs, health: HealthAnswers | None, avoid_texts: Sequence[str]
) -> list[Known]:
    """Other ingredients for the same goal that are not ruled out, best evidence first."""
    goal = goal_of(item, needs)
    if goal is None:
        return []
    others = [
        entry
        for entry in KNOWLEDGE
        if goal in entry.helps and entry is not item.entry and not entry.sunscreen_only
    ]
    fine = [
        entry
        for entry in others
        if (other := name_ingredient(entry.name))
        and not reasons_against(other, health, avoid_texts)
    ]
    return sorted(fine, key=lambda entry: -entry.helps[goal])


def _entry(id_: str, item: Beside) -> RoutineEntry:
    time = item.time or time_of_day(item.category, item.tags)
    return RoutineEntry(id_, item.label, item.category, time, item.tags, item.known)


def beside_text(item: Named, others: Sequence[Beside]) -> str:
    """Only what speaks against using it next to these. Empty: no rule against it."""
    new = _entry("new", Beside(item.name, Category.TARGETED, item.tags))
    lines = []
    for other in others:
        old = _entry("old", other)
        if item.entry and item.entry.once and any(item.entry in known_in(n) for n in other.names):
            lines.append(f"{other.label} already has it, and one product with it is enough.")
            continue
        broken = sorted(
            rule_id
            for rule_id, ids in raw_findings([new, old])
            if len(ids) == 2 and rule_id not in ("R-SUN-01", "R-BAL-01")
        )
        if broken:
            lines.append(f"Not together with {other.label}: {REGISTERED[broken[0]].message}")
        elif breaks_unknown_rule([old], new):
            lines.append(
                f"We could not read the ingredients of {other.label}, so we cannot say whether "
                "it goes with that."
            )
    return "\n".join(lines)


def _when(item: Named) -> str:
    when = time_of_day(Category.TARGETED, item.tags)
    return "" if when is TimeOfDay.BOTH else f"in the {when.value.lower()}"


def _needs_sun(item: Named) -> bool:
    return bool(item.tags & (ACIDS | {IngredientTag.RETINOID}))


def pair_text(item: Named, second: Named) -> str:
    """Two ingredients next to each other, and when each one is used."""
    against = beside_text(item, [Beside(second.name, Category.TARGETED, second.tags)])
    if against:
        return against
    times = [f"{one.name} {_when(one)}" for one in (item, second) if _when(one)]
    lines = [f"We have no rule against using {item.name} with {second.name}."]
    lines += [f"Use {' and '.join(times)}."] if times else []
    if _needs_sun(item) or _needs_sun(second):
        lines.append(REGISTERED["R-SUN-01"].message)
    return "\n".join(lines)


def needs_sunscreen_first(item: Named, routine: Sequence[Beside]) -> bool:
    """Our rules then hide every product with it (R-SUN-01), so the answer says why."""
    new = _entry("new", Beside(item.name, Category.TARGETED, item.tags))
    entries = [new, *(_entry(str(place), one) for place, one in enumerate(routine))]
    return any(rule_id == "R-SUN-01" and "new" in ids for rule_id, ids in raw_findings(entries))


def helps_text(item: Named, needs: Needs) -> str:
    if item.entry is None:
        return item.does or "We have no checked source for what it helps with."
    helps = item.entry.helps
    mine = [w.need for w in needs.wanted if w.need in helps]
    rest = sorted((n for n in helps if n not in mine), key=lambda need: -helps[need])
    shown = [*mine, *rest][:SHOWN_HELPS]
    groups = [
        f"{', '.join(NEED_WORDS[need] for need in group)} ({word} evidence)"
        for word, group in groupby(shown, key=lambda need: EVIDENCE_WORD[helps[need]])
    ]
    return f"It may help with {'; '.join(groups)}."


def in_use(item: Named, routine: Sequence[Beside]) -> bool:
    entry = item.entry
    return entry is not None and any(entry in known_in(n) for one in routine for n in one.names)


def fits_text(
    item: Named, needs: Needs, *, beside: str = "", used: bool = False, pair: str = ""
) -> str:
    """Nothing rules it out: say so first, and how to start when it is new."""
    lines = [
        f"{'Both' if pair else 'It'} can fit you: nothing in your safety check or avoid list rules "
        f"{'them' if pair else 'it'} out.",
        helps_text(item, needs) if not pair else "",
        pair,
    ]
    lines += [
        rule.note for rule in LESS_SUITED if rule.skin in needs.skin and item.tags & rule.tags
    ]
    lines += [beside] if beside else []
    if _when(item) and not pair:
        lines.append(f"Use it {_when(item)}.")
    if _needs_sun(item) and not pair:
        lines.append(REGISTERED["R-SUN-01"].message)
    if not used:
        lines += [REGISTERED["R-PATCH-01"].message, REGISTERED["R-ONE-01"].message]
    return "\n".join(filter(None, [*lines, NO_RULE, NOT_A_DOCTOR]))


def no_text(reasons: Sequence[str], goal: Need | None, option: Known | None) -> str:
    lines = [f"Not for you now. {' '.join(reasons)}", ASK]
    if option and goal:
        lines.append(
            f"Another option for {NEED_WORDS[goal]}: {option.name} "
            f"({EVIDENCE_WORD[option.helps[goal]]} evidence). Your checks do not rule it out."
        )
    return "\n".join([*lines, NOT_A_DOCTOR])


# One of these on both sides means the same group. The other tags are advice, not a family.
_FAMILIES = frozenset(
    {
        IngredientTag.RETINOID,
        IngredientTag.EXFOLIATING_ACID,
        IngredientTag.SALICYLIC_ACID,
        IngredientTag.BENZOYL_PEROXIDE,
        IngredientTag.VITAMIN_C,
        IngredientTag.FRAGRANCE,
    }
)


def _relatives(text: str, label: str, names: Sequence[str]) -> list[str]:
    """Other names for it, and other forms of it."""
    item, info = name_ingredient(text), find_info(label)
    tags = (item.tags if item else tags_for(label)) & _FAMILIES
    entry = item.entry if item else None
    return [
        name
        for name in names
        if tags & tags_for(name)
        or (entry and entry in known_in(name))
        or (info and find_info(name) is info)
        or avoid_hits([text], [name])
    ]


def _same(label: str, names: Sequence[str]) -> list[str]:
    word = re.compile(rf"(?<!\w){re.escape(label.removesuffix('s'))}s?(?!\w)")
    return [name for name in names if label and word.search(normalise_name(name))]


def in_list_text(product: str, names: Sequence[str] | None, typed: str) -> str:
    """Whether a product has this ingredient. It only says "no" about a word we know."""
    start = f"{LIST_START}{product}:"
    if not names:
        return (
            f"{start}\nWe do not have its full ingredient list, so we cannot say whether it has "
            f"{typed}. Look at the pack."
        )
    text = normalise_name(typed)
    label = _ALSO.get(text, text)
    if same := _same(label, names):
        said = f"Yes: its list has {', '.join(same)}."
    elif others := _relatives(text, label, names):
        said = (
            f"There is no {typed} by that name, but its list has {', '.join(others)}. That is "
            "another name for it or belongs to the same group."
        )
    elif name_ingredient(typed) or is_recognised_avoid_entry(typed):
        said = f"No: {typed} is not one of the {len(names)} ingredients on its list."
    else:
        said = (
            f'We do not see "{typed}" among the {len(names)} ingredients on its list, but we do '
            "not know this word. Check the spelling, or look at the pack."
        )
    return f"{start}\n{said}\n{PACK_DECIDES}"


_CLAUSE = re.compile(r"[,;:]\s|\b(?:but|although|though|while|which|because|so)\b")
_HAS = re.compile(r"\b(?:contain\w*|includ\w*|has|have|formulated with|made with)\b")
_DENIES = re.compile(r"\b(?:not|never|none|neither|cannot)\b|n't\b")
_NONE_OF_IT = re.compile(r"\b(?:no|without|free of|free from)(?: (?:any|added|listed))?\s+$")
_NOT_LISTED = re.compile(
    r"^(?:[- ]free\b| (?:is|are|was) (?:not|absent|missing)\b| (?:is|are)n't\b)"
)
_UNKNOWN = re.compile(r"\bno (?:information|data|details)\b|\b(?:know|say|tell|confirm|sure)\b")
_IN_IT = re.compile(
    r"\bcontain|\binclud|\bingredient|\bin (?:it|this|that|the|these|its)\b|\bhas\b"
)
_WORD = re.compile(r"[\w-]*\w")
_LONGEST_NAME = 3  # words


def _named_parts(clause: str) -> list[tuple[int, int, str]]:
    """Where a clause names an ingredient we know. The shortest name counts."""
    words = [
        (m.start(), m.start() + len(m[0].removesuffix("-free")), m[0])
        for m in _WORD.finditer(clause)
    ]
    found: list[tuple[int, int, str]] = []
    for length in range(1, _LONGEST_NAME + 1):
        for first in range(len(words) - length + 1):
            start, end = words[first][0], words[first + length - 1][1]
            inside = any(start <= a and b <= end for a, b, _ in found)
            if not inside and name_ingredient(clause[start:end]):
                found.append((start, end, clause[start:end]))
    return sorted(found)


def unchecked_ingredient(sentence: str, lists: Sequence[Sequence[str] | None]) -> str | None:
    """The ingredient that a sentence of the AI gives these products, or says they do not have,
    against their whole lists. A list that is None confirms nothing."""
    plain = re.sub("[\u2010-\u2015]", "-", sentence).replace("\u2019", "'").casefold()
    for clause in _CLAUSE.split(plain):
        for start, end, typed in _named_parts(clause):
            before, after = clause[:start], clause[end:]
            verb = _HAS.search(before)
            if re.search(r"\byour (?:\w+ )?$", before):
                continue  # a product of the user, not this one
            if _UNKNOWN.search(clause):
                if _IN_IT.search(clause):
                    return typed  # the list can answer it
                continue
            denied = (
                (verb and _DENIES.search(before))
                or _NONE_OF_IT.search(before)
                or _NOT_LISTED.search(after)
            )
            if not denied and not verb:
                continue
            label = _ALSO.get(normalise_name(typed), normalise_name(typed))
            has = [bool(_same(label, n) or _relatives(typed, label, n)) for n in lists if n]
            if None in lists or not has or (any(has) if denied else not any(has)):
                return typed
    return None
