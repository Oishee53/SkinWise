"""Validate every AI answer against its own input before it is used (doc 05, AI guardrails).

An invalid answer is an error, never something to "make work": the caller falls back to code.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.reaction_rules import REACTION_SIGN_RULE, Onset, Symptom

MAX_REASON = 300
_LINK = re.compile(r"https?://|www\.|\.[a-z]{2,4}/", re.IGNORECASE)


class InvalidAiAnswer(ValueError):
    pass


def has_link(text: str) -> bool:
    return bool(_LINK.search(text))


def clean_ai_text(text: str | None) -> str | None:
    """Cut to 300 characters; dropped if it holds a link. Plain text only."""
    if not text:
        return None
    if has_link(text):
        return None
    flat = " ".join(text.split())
    return flat[:MAX_REASON] if flat else None


@dataclass(frozen=True)
class RankedPick:
    id: str
    reason: str | None
    caution: str | None


def check_shortlist(
    ranked_ids: Sequence[str],
    explanations: Mapping[str, tuple[str | None, str | None]],
    input_ids: Sequence[str],
) -> list[RankedPick]:
    """Every input id exactly once, nothing else; reasons only for ids that were sent."""
    if not ranked_ids:
        raise InvalidAiAnswer("empty order")
    if len(set(ranked_ids)) != len(ranked_ids):
        raise InvalidAiAnswer("duplicate id")
    if set(ranked_ids) != set(input_ids):
        raise InvalidAiAnswer("ids differ from the input")
    picks = []
    for position, item_id in enumerate(ranked_ids):
        reason, caution = explanations.get(item_id, (None, None)) if position < 3 else (None, None)
        picks.append(RankedPick(item_id, clean_ai_text(reason), clean_ai_text(caution)))
    return picks


def check_compose(
    picks: Mapping[str, str], top_by_category: Mapping[str, Sequence[str]]
) -> dict[str, str]:
    """One id per category, each from that category's top 3, no duplicates."""
    if set(picks) != set(top_by_category):
        raise InvalidAiAnswer("categories differ from the input")
    if len(set(picks.values())) != len(picks):
        raise InvalidAiAnswer("duplicate id")
    for category, item_id in picks.items():
        if item_id not in list(top_by_category[category])[:3]:
            raise InvalidAiAnswer("id outside the top 3")
    return dict(picks)


@dataclass(frozen=True)
class ReadReaction:
    item_id: str | None  # None: unclear
    symptoms: tuple[Symptom, ...]
    warning_signs: tuple[str, ...]
    onset: Onset | None
    strength: int | None
    eased_after_washing: bool | None
    off_topic: bool


def check_reaction_read(
    item_id: str | None,
    symptoms: Sequence[str],
    warning_signs: Sequence[str],
    onset: str | None,
    strength: int | None,
    eased: bool | None,
    off_topic: bool,
    routine_ids: Sequence[str],
) -> ReadReaction:
    """Only routine item ids of this user and values from the fixed sets."""
    if item_id is not None and item_id not in routine_ids:
        raise InvalidAiAnswer("unknown item")
    try:
        parsed_symptoms = tuple(dict.fromkeys(Symptom(item) for item in symptoms))
        parsed_onset = Onset(onset) if onset else None
    except ValueError:
        raise InvalidAiAnswer("value outside the fixed set") from None
    if any(sign not in REACTION_SIGN_RULE for sign in warning_signs):
        raise InvalidAiAnswer("unknown warning sign")
    if strength is not None and not 1 <= strength <= 5:
        raise InvalidAiAnswer("strength outside 1 to 5")
    return ReadReaction(
        item_id=item_id,
        symptoms=parsed_symptoms,
        warning_signs=tuple(dict.fromkeys(warning_signs)),
        onset=parsed_onset,
        strength=strength,
        eased_after_washing=eased,
        off_topic=off_topic,
    )
