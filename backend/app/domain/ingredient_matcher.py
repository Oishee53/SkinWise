"""Ingredient names to safety tags, and avoid-list matching.

A name matches a list when it is a listed name, has one as a bracketed or slashed alternative, or
ends with one ("Capryloyl Salicylic Acid"). A name on no list gets no tag: that is the known limit
written down in doc 05.
"""

from collections.abc import Iterable

from app.domain.ingredient_lists import SAFETY_LISTS
from app.domain.ingredient_parser import name_variants, normalise_name
from app.domain.safety_outcome import IngredientTag

_TAGS_BY_NAME: dict[str, frozenset[IngredientTag]] = {}
for _list in SAFETY_LISTS:
    for _name in _list.names:
        _TAGS_BY_NAME[_name] = _TAGS_BY_NAME.get(_name, frozenset()) | {_list.tag}


def tags_for(name: str) -> frozenset[IngredientTag]:
    found: frozenset[IngredientTag] = frozenset()
    for variant in name_variants(name):
        words = variant.split()
        for start in range(len(words)):
            found |= _TAGS_BY_NAME.get(" ".join(words[start:]), frozenset())
    return found


def tags_of(names: Iterable[str]) -> frozenset[IngredientTag]:
    found: frozenset[IngredientTag] = frozenset()
    for name in names:
        found |= tags_for(name)
    return found


def is_listed(name: str) -> bool:
    return bool(tags_for(name))


# Recognised avoid entries (the profile pick-list) mapped to how they match. A tag match uses
# the safety lists; a word match looks for the word inside a normalised name.
_AVOID_TAGS: dict[str, IngredientTag] = {"fragrance": IngredientTag.FRAGRANCE}
_AVOID_WORDS: dict[str, tuple[str, ...]] = {
    "essential oils": (" oil",),
    "alcohol denat.": ("alcohol denat", "sd alcohol"),
    "lanolin": ("lanolin",),
    "parabens": ("paraben",),
    "sulfates (sls)": ("lauryl sulfate", "laureth sulfate"),
    "propylene glycol": ("propylene glycol",),
    "benzyl alcohol": ("benzyl alcohol",),
    "methylisothiazolinone": ("methylisothiazolinone",),
    "formaldehyde releasers": (
        "dmdm hydantoin",
        "imidazolidinyl urea",
        "diazolidinyl urea",
        "quaternium-15",
        "sodium hydroxymethylglycinate",
        "bronopol",
    ),
    "cocamidopropyl betaine": ("cocamidopropyl betaine",),
    "nickel": ("nickel",),
    "nut oils (almond, peanut)": ("almond", "peanut", "arachis", "prunus amygdalus"),
    "soy": ("soy", "glycine soja"),
}
# Plant names that make an "oil" essential, so "essential oils" does not catch jojoba oil.
_ESSENTIAL_PLANTS = (
    "lavender",
    "lavandula",
    "tea tree",
    "melaleuca",
    "peppermint",
    "mentha",
    "eucalyptus",
    "rosemary",
    "rosmarinus",
    "orange",
    "citrus",
    "lemon",
    "bergamot",
    "ylang",
    "cananga",
    "geranium",
    "pelargonium",
    "chamomile",
    "chamomilla",
    "sage",
    "salvia",
    "jasmine",
    "jasminum",
    "juniper",
    "juniperus",
    "patchouli",
    "pogostemon",
    "cedarwood",
    "cedrus",
    "clove",
    "eugenia",
)


def _word_hit(entry: str, variant: str) -> bool:
    words = _AVOID_WORDS[entry]
    if entry == "essential oils":
        return variant.endswith(" oil") and any(p in variant for p in _ESSENTIAL_PLANTS)
    return any(word in variant for word in words)


def avoid_hits(avoid_texts: Iterable[str], names: Iterable[str]) -> tuple[str, ...]:
    """The label names that match the avoid list.

    A recognised entry matches its tag or words. Any other typed entry matches exact text only,
    so "alcohol" does not match "cetyl alcohol".
    """
    entries = [normalise_name(text) for text in avoid_texts]
    hits: list[str] = []
    for name in names:
        variants = name_variants(name)
        name_tags = tags_for(name)
        for entry in entries:
            if entry in _AVOID_TAGS and _AVOID_TAGS[entry] in name_tags:
                hits.append(name)
                break
            if entry in _AVOID_WORDS and any(_word_hit(entry, v) for v in variants):
                hits.append(name)
                break
            if entry in variants:
                hits.append(name)
                break
    return tuple(hits)


def is_recognised_avoid_entry(text: str) -> bool:
    key = normalise_name(text)
    return key in _AVOID_TAGS or key in _AVOID_WORDS or key in _TAGS_BY_NAME
