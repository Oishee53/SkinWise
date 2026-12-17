"""The skin profile: allowed values, checks, the default weather, avoid-list matching.

Every message here is fixed text. None repeats what the user typed.
"""

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from enum import Enum, StrEnum
from typing import Any

from app.domain.common_allergens import COMMON_ALLERGENS

MAX_AVOID_ENTRIES = 30
MAX_AVOID_LENGTH = 60
MAX_OTHER_CONCERNS = 2
MAX_BUDGET_BDT = 100_000

# Bangladesh has no daylight saving, so a fixed offset is enough.
BANGLADESH = timezone(timedelta(hours=6))


class SkinType(StrEnum):
    OILY = "oily"
    DRY = "dry"
    COMBINATION = "combination"
    NORMAL = "normal"
    NOT_SURE = "not_sure"


class Tri(StrEnum):
    YES = "yes"
    NO = "no"
    NOT_SURE = "not_sure"


class Concern(StrEnum):
    BREAKOUTS = "breakouts"
    DARK_MARKS = "dark_marks"
    DRYNESS = "dryness"
    OILINESS = "oiliness"
    UNEVEN_DULL = "uneven_dull"
    FINE_LINES = "fine_lines"
    SUN_PROTECTION = "sun_protection"


class Weather(StrEnum):
    HOT_HUMID = "hot_humid"
    COOL_DRY = "cool_dry"


class ProfileInvalid(ValueError):
    """The profile has a value that is not allowed. The message is safe to show."""


@dataclass(frozen=True)
class AvoidEntry:
    text: str  # as typed, with inner spaces tidied
    recognised: bool  # on the pick-list


@dataclass(frozen=True)
class Profile:
    skin_type: SkinType
    acne_prone: Tri
    dehydrated: Tri
    sensitive: Tri
    top_goal: Concern
    other_concerns: tuple[Concern, ...]
    weather: Weather
    air_conditioning: bool | None
    avoid_list: tuple[AvoidEntry, ...]
    budget_bdt: int


def normalise_entry(text: str) -> str:
    """The key used to compare avoid entries: look-alike forms, capitals and spaces ignored."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


_KNOWN = frozenset(normalise_entry(name) for name in COMMON_ALLERGENS)


def same_profile(a: Profile, b: Profile) -> bool:
    """True when nothing a rule or a search could use has changed.

    Capitals and spacing in an avoid entry, and the order of the entries, do not count.
    """

    def key(profile: Profile) -> tuple[object, ...]:
        entries = sorted(normalise_entry(entry.text) for entry in profile.avoid_list)
        return (replace(profile, avoid_list=()), tuple(entries))

    return key(a) == key(b)


def default_weather(now: datetime) -> Weather:
    """Cool and dry from November to February, hot and humid otherwise (Bangladesh time)."""
    month = now.astimezone(BANGLADESH).month
    return Weather.COOL_DRY if month in (11, 12, 1, 2) else Weather.HOT_HUMID


def avoid_entries(texts: Sequence[str]) -> tuple[AvoidEntry, ...]:
    """Builds entries from texts that were already checked (used when reading from storage)."""
    return tuple(AvoidEntry(text, normalise_entry(text) in _KNOWN) for text in texts)


def _parse[E: Enum](enum: type[E], value: object, message: str) -> E:
    try:
        return enum(value)
    except ValueError:
        raise ProfileInvalid(message) from None


def _clean_avoid_list(entries: Sequence[str]) -> tuple[AvoidEntry, ...]:
    kept: dict[str, str] = {}
    for raw in entries:
        if not isinstance(raw, str):
            raise ProfileInvalid("Each avoid entry must be text.")
        if any(unicodedata.category(char).startswith("C") for char in raw):
            raise ProfileInvalid("An avoid entry has a character that is not allowed.")
        text = " ".join(raw.split())
        if not text:
            continue
        if len(text) > MAX_AVOID_LENGTH:
            raise ProfileInvalid(f"An avoid entry can be at most {MAX_AVOID_LENGTH} characters.")
        kept.setdefault(normalise_entry(text), text)
    if len(kept) > MAX_AVOID_ENTRIES:
        raise ProfileInvalid(f"The avoid list can have at most {MAX_AVOID_ENTRIES} entries.")
    return avoid_entries(list(kept.values()))


def build_profile(
    *,
    skin_type: Any,
    acne_prone: Any,
    dehydrated: Any,
    sensitive: Any,
    top_goal: Any,
    other_concerns: Sequence[Any],
    weather: Any,
    air_conditioning: Any,
    avoid_list: Sequence[Any],
    budget_bdt: Any,
) -> Profile:
    """Checks every value and returns the profile, or raises ProfileInvalid."""
    goal = _parse(Concern, top_goal, "Choose a top goal from the list.")
    concerns = tuple(
        _parse(Concern, item, "Choose concerns from the list.") for item in other_concerns
    )
    if len(concerns) > MAX_OTHER_CONCERNS:
        raise ProfileInvalid(f"Choose at most {MAX_OTHER_CONCERNS} other concerns.")
    if len(set(concerns)) != len(concerns) or goal in concerns:
        raise ProfileInvalid("Each concern can be chosen once, and not again as the top goal.")
    if air_conditioning is not None and not isinstance(air_conditioning, bool):
        raise ProfileInvalid("Air-conditioning must be yes or no.")
    # `type(...) is int` also refuses True and False, which Python counts as whole numbers.
    if type(budget_bdt) is not int or not 1 <= budget_bdt <= MAX_BUDGET_BDT:
        raise ProfileInvalid(f"The budget must be a whole number from 1 to {MAX_BUDGET_BDT} BDT.")
    return Profile(
        skin_type=_parse(SkinType, skin_type, "Choose a skin type from the list."),
        acne_prone=_parse(Tri, acne_prone, "Answer yes, no or not sure."),
        dehydrated=_parse(Tri, dehydrated, "Answer yes, no or not sure."),
        sensitive=_parse(Tri, sensitive, "Answer yes, no or not sure."),
        top_goal=goal,
        other_concerns=concerns,
        weather=_parse(Weather, weather, "Choose the weather from the list."),
        air_conditioning=air_conditioning,
        avoid_list=_clean_avoid_list(avoid_list),
        budget_bdt=budget_bdt,
    )
