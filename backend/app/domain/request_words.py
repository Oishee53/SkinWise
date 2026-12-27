"""Reads a simple request without the AI (feature 28): used only when the AI cannot be reached.
What it does not clearly understand stays None, and the user is sent to the normal search."""

import re
from dataclasses import dataclass

from app.domain.routine_rules import Category
from app.domain.skin_profile import Concern
from app.domain.warning_words import plain_words


@dataclass(frozen=True)
class SimpleRequest:
    category: Category | None  # None: a whole routine
    concern: Concern | None
    max_price_bdt: int = 0  # 0: only the budget of the profile


# Every other word must be one of these, so a message that says anything more is not guessed at.
_FILLER = re.compile(
    r"\b(a|an|the|i|me|my|mine|you|your|we|to|for|with|and|or|of|on|is|it|am|have|has|get|got|can"
    r"|could|would|will|please|pls|plz|hi|hello|hey|want|wanna|need|looking|look|like|suggest"
    r"|suggestion|recommend|recommendation|find|give|show|build|make|create|choose|pick|buy|tell"
    r"|best|good|nice|new|some|any|one|whole|full|complete|entire|daily|simple|korean|k|beauty"
    r"|skin|skincare|care|face|facial|products?|cream|gel|type|help|goals?|concerns?|suits?|which"
    r"|combination|normal|prone)\b"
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


def read_request(message: str) -> SimpleRequest | None:
    text = plain_words(re.sub(r"(?<=\d),(?=\d)", "", message.replace("৳", " taka ")))
    price = _PRICE.search(text)
    limit = int(price[1]) if price else 0
    categories = [category for category, words in _CATEGORIES if words.search(text)]
    concerns = [concern for concern, words in _CONCERNS if words.search(text)]
    rest = _PRICE.sub(" ", text, count=1)
    for known in (*(w for _, w in _CATEGORIES), *(w for _, w in _CONCERNS), _ROUTINE, _FILLER):
        rest = known.sub(" ", rest)
    if re.search(r"\w", rest):
        return None
    concern = concerns[0] if len(concerns) == 1 else None
    if _ROUTINE.search(text):
        # A price could be for each product or for all of them: not guessed.
        return SimpleRequest(None, concern) if not categories and not limit else None
    return SimpleRequest(categories[0], concern, limit) if len(categories) == 1 else None
