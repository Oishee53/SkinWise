"""Reads the user's words without the AI. A whole simple request (feature 28) only when the AI
cannot be reached: what is not clear stays None, and the user is sent to the normal search. The
concerns and whether a kind of product is named (feature 35) with every search of the agent."""

import re
from dataclasses import dataclass

from app.domain.routine_rules import Category
from app.domain.skin_profile import Concern
from app.domain.warning_words import plain_words


@dataclass(frozen=True)
class SimpleRequest:
    category: Category | None  # None: the best of each kind
    concerns: tuple[Concern, ...]
    max_price_bdt: int = 0  # 0: only the budget of the profile
    whole_routine: bool = False


# Every other word must be one of these, so a message that says anything more is not guessed at.
_FILLER = re.compile(
    r"\b(a|an|the|i|me|my|mine|you|your|we|to|for|with|and|or|of|on|is|it|am|have|has|get|got|can"
    r"|could|would|will|please|pls|plz|hi|hello|hey|want|wanna|need|looking|look|like|suggest"
    r"|suggestion|recommend|recommendation|find|give|show|build|make|create|choose|pick|buy|tell"
    r"|best|good|nice|new|some|any|one|whole|full|complete|entire|daily|simple|korean|k|beauty"
    r"|skin|skincare|care|face|facial|products?|cream|gel|type|help|goals?|concerns?|suits?|which"
    r"|combination|normal|prone|something|anything)\b"
)
_PRICE = re.compile(
    r"\b(?:under|below|within|less than|up to|upto|max(?:imum)?) (?:tk |bdt |taka )?"
    r"([1-9]\d{1,5}) ?(?:tk|bdt|taka)?\b"
)
_ROUTINE = re.compile(r"\broutine\b")
_CATEGORIES: tuple[tuple[Category, re.Pattern[str]], ...] = (
    (Category.SUNSCREEN, re.compile(r"\bsun ?(screen|block|cream)s?\b|\bspf\b")),
    (Category.CLEANSER, re.compile(r"\bcleansers?\b|\bface ?wash(es)?\b")),
    (Category.MOISTURISER, re.compile(r"\bmoisturi[sz]ers?\b")),
    (Category.TARGETED, re.compile(r"\bserums?\b|\bampoules?\b|\btreatments?\b")),
)
_CONCERNS: tuple[tuple[Concern, re.Pattern[str]], ...] = (
    (Concern.DARK_MARKS, re.compile(r"\b(dark|black|brown) (marks?|spots?)\b|\bpigment\w*")),
    (
        Concern.BREAKOUTS,
        re.compile(r"\b(acne|pimples?|breakouts?|blackheads?|whiteheads?)\b"),
    ),
    (Concern.FINE_LINES, re.compile(r"\bfine lines?\b|\bwrinkles?\b|\bage?ing\b")),
    (Concern.UNEVEN_DULL, re.compile(r"\bdull\w*|\buneven\b|\bglow\w*|\bbright\w*")),
    (Concern.OILINESS, re.compile(r"\boil(y|iness)\b|\bsebum\b")),
    (Concern.DRYNESS, re.compile(r"\bdry(ness)?\b|\bdehydrated\b|\bflaky\b")),
)
# Words that point at some kind of product, also one we do not have. Which one, the AI decides.
_KIND = re.compile(
    r"\b(creams?|lotions?|gels?|wash(es|ing)?|facewash|cleans\w*|soaps?|foams?|toners?|essences?"
    r"|masks?|peels?|peeling|exfoliat\w*|scrubs?|oils?|balms?|sticks?|sunblocks?|suncreams?"
    r"|moisturi\w*|emulsions?|mists?|patch(es)?|actives?|routine|missing)\b"
)
_NOT = frozenset({"no", "not", "without", "never", "don't", "dont", "isn't", "isnt"})


def concerns_in(message: str) -> tuple[Concern, ...]:
    """Every concern the words name, but not one after "no" or "not"."""
    text = plain_words(message)
    return tuple(
        concern
        for concern, words in _CONCERNS
        if any(
            _NOT.isdisjoint(text[: found.start()].rpartition(" . ")[2].split()[-2:])
            for found in words.finditer(text)
        )
    )


def names_a_kind(message: str) -> bool:
    text = plain_words(message)
    return bool(_KIND.search(text)) or any(words.search(text) for _, words in _CATEGORIES)


def read_request(message: str) -> SimpleRequest | None:
    text = plain_words(re.sub(r"(?<=\d),(?=\d)", "", message.replace("৳", " taka ")))
    price = _PRICE.search(text)
    limit = int(price[1]) if price else 0
    categories = [category for category, words in _CATEGORIES if words.search(text)]
    concerns = tuple(concern for concern, words in _CONCERNS if words.search(text))
    rest = _PRICE.sub(" ", text, count=1)
    for known in (*(w for _, w in _CATEGORIES), *(w for _, w in _CONCERNS), _ROUTINE, _FILLER):
        rest = known.sub(" ", rest)
    if re.search(r"\w", rest):
        return None
    if _ROUTINE.search(text):
        # A price could be for each product or for all of them: not guessed.
        plain = not categories and not limit
        return SimpleRequest(None, concerns, whole_routine=True) if plain else None
    if not categories:
        return SimpleRequest(None, concerns, limit) if concerns else None
    return SimpleRequest(categories[0], concerns, limit) if len(categories) == 1 else None
