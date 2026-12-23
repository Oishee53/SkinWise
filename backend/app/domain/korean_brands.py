"""The reviewed list of Korean brands (D-19). A product from any other brand is never used.

DRAFT: the owner approves this list after looking at the real shop (slice 4a, step 0).
"""

from app.domain.ingredient_parser import normalise_name

KOREAN_BRANDS: frozenset[str] = frozenset(
    {
        "abib",
        "anua",
        "aestura",
        "axis-y",
        "banila co",
        "beauty of joseon",
        "benton",
        "by wishtrend",
        "cosrx",
        "dr. jart+",
        "dr.g",
        "etude",
        "goodal",
        "haruharu wonder",
        "heimish",
        "i'm from",
        "illiyoon",
        "innisfree",
        "isntree",
        "klairs",
        "laneige",
        "ma:nyo",
        "mediheal",
        "missha",
        "mixsoon",
        "neogen",
        "numbuzin",
        "purito",
        "round lab",
        "skin1004",
        "skinfood",
        "some by mi",
        "sulwhasoo",
        "tocobo",
        "torriden",
        "tirtir",
        "medicube",
        "jumiso",
        "nacific",
        "pyunkang yul",
    }
)


def is_korean_brand(brand: str) -> bool:
    return normalise_name(brand) in KOREAN_BRANDS
