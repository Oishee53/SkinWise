"""What the agent may know of the chat so far (feature 32). The page sends the chat back; nothing
is saved. The user's lines about health are left out as a whole. Of the agent's own answers only
the sentences that sound like it are, or a buyer's "reaction" would hide which products were shown.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from app.domain.agent_checks import Route, route
from app.domain.how_to_use import HOW_TO_START
from app.domain.ingredient_answer import INGREDIENT_START, LIST_START
from app.domain.product import Product, clean_text
from app.domain.product_search import names_in_order
from app.services.agent_graph import ALLERGY_TEXT, ASK_REACTION_TEXT, HEALTH_TEXT, REACTION_TEXT
from app.services.ports import ChatLine

_SHOWN = "Shown: "  # the page writes the products under an answer behind this
# Some of these follow from a safety answer, so the AI never reads them (D-05).
_BY_CODE = (
    HOW_TO_START,
    INGREDIENT_START,
    LIST_START,
    REACTION_TEXT,
    ASK_REACTION_TEXT,
    HEALTH_TEXT,
    ALLERGY_TEXT,
)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+")


@dataclass(frozen=True)
class Memory:
    lines: tuple[ChatLine, ...]
    shown: tuple[tuple[Product, ...], ...]  # for each answer with products, the newest first


def recall(earlier: Sequence[ChatLine], catalogue: Callable[[], Sequence[Product]]) -> Memory:
    products = catalogue() if any(_SHOWN in line.text for line in earlier) else ()
    lines: list[ChatLine] = []
    shown: list[tuple[Product, ...]] = []
    for line in earlier:
        if line.role == "user":
            if route(line.text) is Route.AGENT:
                lines.append(line)
            continue
        text, mark, names = line.text.rpartition(_SHOWN)
        # Only names from our own catalogue: the page could send anything here.
        found = names_in_order(names, products) if mark else []
        said = _allowed(text if mark else names)
        if found:
            shown.append(tuple(found))
            said = f"{said} {_SHOWN}{', '.join(map(_label, found))}.".strip()
        if said:
            lines.append(replace(line, text=said))
    return Memory(tuple(lines), tuple(reversed(shown)))


def _allowed(text: str) -> str:
    if text.startswith(_BY_CODE):
        return ""
    kept = " ".join(s for s in _SENTENCE.split(text.strip()) if route(s) is Route.AGENT)
    return kept if route(kept) is Route.AGENT else ""


def _label(product: Product) -> str:
    price = f" ({product.price_bdt} taka)" if product.price_bdt else ""
    return clean_text(product.display_name, 100) + price
