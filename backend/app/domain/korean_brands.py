"""The list of Korean brands (D-19). A product from any other brand is never used.

Kept as the names we show. The owner approves changes to this list.
"""

import re
import unicodedata

from app.domain.ingredient_parser import normalise_name

BRAND_NAMES: tuple[str, ...] = (
    "3W Clinic",
    "A'pieu",
    "Abib",
    "Acwell",
    "Aestura",
    "Anua",
    "APLB",
    "Aprilskin",
    "Arencia",
    "Aromatica",
    "Axis-Y",
    "B-Lab",
    "Banila Co",
    "Beauty of Joseon",
    "beplain",
    "Benton",
    "Biodance",
    "By Wishtrend",
    "Carenel",
    "Celimax",
    "Centellian24",
    "Cos De Baha",
    "COSRX",
    "Coxir",
    "Dabo",
    "Dr. Althea",
    "Dr. Ceuracle",
    "Dr. Jart+",
    "Dr.G",
    "Eqqualberry",
    "Etude",
    "Farmstay",
    "Frudia",
    "Fully",
    "Goodal",
    "Hanskin",
    "Haruharu Wonder",
    "Heimish",
    "I'm From",
    "Illiyoon",
    "Innisfree",
    "Isntree",
    "iUNIK",
    "Jigott",
    "Jumiso",
    "K-Secret",
    "Kaine",
    "Klairs",
    "Laneige",
    "Make P:rem",
    "Ma:nyo",
    "Mary&May",
    "Medi-Peel",
    "Mediheal",
    "Medicube",
    "Missha",
    "Mixsoon",
    "Nacific",
    "Neogen",
    "Nineless",
    "Numbuzin",
    "Purito",
    "Pyunkang Yul",
    "Round Lab",
    "Rovectin",
    "Secret Key",
    "SKIN1004",
    "Skinfood",
    "Some By Mi",
    "Sulwhasoo",
    "Tiam",
    "Tirtir",
    "Tocobo",
    "Tony Moly",
    "Torriden",
    "The Face Shop",
    "VT Cosmetics",
    "W.Skin Laboratory",
)

KOREAN_BRANDS: frozenset[str] = frozenset(normalise_name(name) for name in BRAND_NAMES)

_NOT_WORD = re.compile(r"[^a-z0-9]+")


def _words(text: str) -> list[str]:
    folded = unicodedata.normalize("NFKC", text).casefold().replace("'", "").replace("’", "")
    return [word for word in _NOT_WORD.split(folded) if word]


_BY_LETTERS = {"".join(_words(name)): name for name in BRAND_NAMES}


def is_korean_brand(brand: str) -> bool:
    return normalise_name(brand) in KOREAN_BRANDS


def from_brand(name: str, brand: str) -> str | None:
    """The name from its brand on: a shop writes "Remarkable COSRX Rich Cream". None: the brand is
    not in it."""
    words = name.split()
    rests = (" ".join(words[start:]) for start in range(len(words)))
    return next((rest for rest in rests if brand_in_name(rest) == brand), None)


def brand_in_name(name: str) -> str | None:
    """The listed brand a product name (or address) starts with, whole words only."""
    letters = ""
    found: str | None = None
    for word in _words(name)[:5]:
        letters += word
        found = _BY_LETTERS.get(letters, found)
    return found
