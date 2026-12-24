"""Clean and split a pasted or scraped ingredient list, and decide whether it is readable.

A list is readable only if it has at least 5 names and no "..." or "etc." (doc 05). Commas
inside a name ("1,2-Hexanediol") and inside brackets do not split it.
"""

import re
import unicodedata
from dataclasses import dataclass

MAX_LIST_CHARACTERS = 3000
MAX_LIST_NAMES = 120
MIN_READABLE_NAMES = 5

_PERCENT = re.compile(r"\(?\s*\d+(?:[.,]\d+)?\s*%\s*\)?")
_BRACKET = re.compile(r"\(([^()]*)\)")
_PARTS = re.compile(r"[()\[\]/,;]")
_ELLIPSIS = re.compile(r"\.\.\.|…|\betc\b\.?", re.IGNORECASE)
# Two names with a full stop or a star between them instead of a comma (seen on real pages).
_RUN_ON = re.compile(r"(?<=[a-z)'%])\.\s+(?=[A-Z*])|(?<=\w)\s+\*(?=[A-Za-z])")
MAX_NAME_CHARACTERS = 100  # longer than any real name: several names have run together
_LABEL = re.compile(r"^\s*(full\s+)?ingredients?\s*(list)?\s*:\s*", re.IGNORECASE)


class ListTooLong(ValueError):
    """Over 3000 characters or 120 names. The message is safe to show."""


@dataclass(frozen=True)
class ParsedList:
    names: tuple[str, ...]  # cleaned names as written on the label, in label order
    readable: bool
    reason: str | None = None  # why it is not readable; fixed text


def normalise_name(name: str) -> str:
    """The comparison key: look-alikes, capitals, spacing and percentages ignored."""
    text = unicodedata.normalize("NFKC", name).casefold()
    text = _PERCENT.sub(" ", text)
    text = text.replace("*", " ").strip(" .;:")
    return " ".join(text.split())


def name_variants(name: str) -> frozenset[str]:
    """Every key a label name can match: "Aqua (Water)" gives "aqua" and "water",
    and "Fragrance / Parfum" gives both words."""
    base = normalise_name(name)
    variants = {base}
    without = " ".join(_BRACKET.sub(" ", base).split())
    if without:
        variants.add(without)
    # Each part on its own, also when a bracket is never closed: "Salicylic Acid (BHA; 2%)".
    variants |= {" ".join(part.split()) for part in _PARTS.split(base)}
    return frozenset(item for item in variants if item)


def _split(text: str) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    depth = 0
    for index, char in enumerate(text):
        if char in "([":
            depth += 1
        elif char in ")]":
            depth = max(0, depth - 1)
        is_separator = char in ",\n;" and depth == 0
        if char == "," and is_separator:
            before = text[index - 1] if index > 0 else ""
            after = text[index + 1] if index + 1 < len(text) else ""
            is_separator = not (before.isdigit() and after.isdigit())
        if is_separator:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    return parts


def parse_list(text: str) -> ParsedList:
    """Splits a list. Raises ListTooLong; an unreadable list still returns its names."""
    if len(text) > MAX_LIST_CHARACTERS:
        raise ListTooLong(f"An ingredient list can be at most {MAX_LIST_CHARACTERS} characters.")
    has_ellipsis = _ELLIPSIS.search(text) is not None
    body = _RUN_ON.sub(", ", _LABEL.sub("", text.strip()))
    names: list[str] = []
    for raw in _split(body):
        cleaned = " ".join(_ELLIPSIS.sub(" ", raw).split()).strip(" .")
        if cleaned and not any(unicodedata.category(c).startswith("C") for c in cleaned):
            names.append(cleaned[:120])
    if len(names) > MAX_LIST_NAMES:
        raise ListTooLong(f"An ingredient list can have at most {MAX_LIST_NAMES} names.")
    if has_ellipsis:
        return ParsedList(tuple(names), False, "The list is cut short (it has '...' or 'etc.').")
    if len(names) < MIN_READABLE_NAMES:
        return ParsedList(tuple(names), False, "The list has fewer than 5 ingredients.")
    if any(len(name) > MAX_NAME_CHARACTERS for name in names):
        return ParsedList(tuple(names), False, "Some ingredient names have run together.")
    return ParsedList(tuple(names), True)
