"""Finding products by the words people use (feature 26, improvement step 2). Pure."""

import re
from collections.abc import Sequence
from difflib import SequenceMatcher

from app.domain.product import Product, normalise_product_name
from app.domain.routine_rules import Category

_FILLER = frozenset(("the", "a", "an", "one", "of", "from", "by", "with", "and", "my", "for"))
_FILLER |= {"korean", "product", "best", "i", "m", "s"}
# What people call each kind. "Sunscreen" also finds a "Sun Cream" or a "Sunblock".
_KIND: dict[str, Category] = {
    word: category
    for category, words in {
        Category.CLEANSER: "cleanser cleansing cleaner foam face wash facewash",
        Category.MOISTURISER: "moisturiser moisturizer moisturising moisturizing cream lotion",
        Category.SUNSCREEN: "sunscreen sunblock sun spf",
        Category.TARGETED: "serum ampoule essence treatment",
    }.items()
    for word in words.split()
}
_ALIKE = 0.85  # "centela" and "centella"
_TYPO_LENGTH = 5
_JOINED_LENGTH = 4  # "roundlab", or the "1004" of "Skin1004"


def _in_name(word: str, names: Sequence[str], joined: str) -> bool:
    return (
        word in names
        or (len(word) > 2 and any(name.startswith(word) for name in names))
        or any(len(name) >= _JOINED_LENGTH and word.startswith(name) for name in names)
        or (len(word) >= _JOINED_LENGTH and word in joined)
        or (
            len(word) >= _TYPO_LENGTH
            and any(SequenceMatcher(None, word, name).ratio() >= _ALIKE for name in names)
        )
    )


def match_words(query: str, products: Sequence[Product]) -> list[Product]:
    """Products whose name has every word of the query, in any order; the closest name first. A
    word for the kind may also match the category. One word that fits nowhere means no match: a
    wrong product is worse than "not found"."""
    said = normalise_product_name(query).split()
    words = [word for word in said if word not in _FILLER]
    found: list[tuple[int, int, str, Product]] = []
    for product in products:
        name = normalise_product_name(product.display_name)
        names, joined = name.split(), name.replace(" ", "")
        in_name = [word for word in words if _in_name(word, names, joined)]
        fits = all(w in in_name or _KIND.get(w) is product.category for w in words)
        if fits and any(word not in _KIND for word in in_name):
            # Small words decide between matches: "from" is part of the brand "I'm From".
            unheard = sum(word in _FILLER and word not in names for word in said)
            found.append((unheard, len(names) - len(in_name), name, product))
    return [product for *_, product in sorted(found, key=lambda match: match[:3])]


_DETAILS = re.compile(
    r"\([^)]*\)|\bspf\s*\d+\+*|\bpa\s*\++|\d+(\.\d+)?\s*%|\d+(\.\d+)?\s*(ml|g)\b", re.IGNORECASE
)


def name_key(text: str) -> str:
    """The name without size, SPF, strength, spaces and signs."""
    return normalise_product_name(_DETAILS.sub(" ", text)).replace(" ", "")


def _named_at(text: str, products: Sequence[Product]) -> list[tuple[int, Product]]:
    """The products a text names, and where. The longest name goes first and is taken out, so
    "Rice Cream Rich" does not also count as "Rice Cream"."""
    said = name_key(text)
    found: list[tuple[int, Product]] = []
    for product in sorted(products, key=lambda p: -len(name_key(p.display_name))):
        key = name_key(product.display_name)
        if key and (place := said.find(key)) >= 0:
            found.append((place, product))
            said = said.replace(key, "|" * len(key), 1)
    return found


def names_in(text: str, products: Sequence[Product]) -> list[Product]:
    """The products a text names, the longest name first."""
    return [product for _, product in _named_at(text, products)]


_SHORTEST_NAME = 3  # words


def shortened_in(
    text: str, products: Sequence[Product], others: Sequence[Product]
) -> list[Product]:
    """The products a text names by the first words of a long name: at least three words and half
    of the name, and only when no other product (or one of `others`) starts the same."""
    said = name_key(text)
    known = [*products, *others]
    for key in sorted((name_key(p.display_name) for p in known), key=len, reverse=True):
        said = said.replace(key, "|") if key else said  # full names are found by names_in
    found: list[Product] = []
    for product in products:
        words = normalise_product_name(_DETAILS.sub(" ", product.display_name)).split()
        for size in range(len(words) - 1, _SHORTEST_NAME - 1, -1):
            start = "".join(words[:size])
            if size * 2 < len(words) or start not in said:
                continue
            alike = [p for p in known if name_key(p.display_name).startswith(start)]
            if len({name_key(p.display_name) for p in alike}) == 1:
                found.append(product)
            break
    return found


def names_in_order(text: str, products: Sequence[Product]) -> list[Product]:
    """The products a text names, in the order of the text."""
    return [product for _, product in sorted(_named_at(text, products), key=lambda n: n[0])]
