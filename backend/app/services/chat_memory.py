"""What the agent may know of the saved chat so far (features 32 and 34). The user's lines about
health are left out as a whole. Of the agent's own answers only the sentences that sound like it
are, or a buyer's "reaction" would hide which products were shown.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from app.domain.agent_checks import Route, route
from app.domain.how_to_use import HOW_TO_START
from app.domain.ingredient_answer import INGREDIENT_START, LIST_START
from app.domain.product import Product, clean_text
from app.domain.records import ChatTurn
from app.services.agent_graph import ALLERGY_TEXT, ASK_REACTION_TEXT, HEALTH_TEXT, REACTION_TEXT
from app.services.ports import ChatLine

TURNS_READ = 4  # by the AI; code knows the products of the whole chat
MAX_LINE = 600
_SHOWN = "Shown: "  # the products under an answer go behind this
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
    asked: tuple[str, ...] = ()  # every question of the user that the AI may read, in order


def recall(turns: Sequence[ChatTurn], shown_in: Callable[[ChatTurn], Sequence[Product]]) -> Memory:
    lines: list[ChatLine] = []
    shown: list[tuple[Product, ...]] = []
    for place, turn in enumerate(turns, 1):
        products = tuple(shown_in(turn))
        if products:
            shown.append(products)
        if place <= len(turns) - TURNS_READ:
            continue
        if turn.question and route(turn.question) is Route.AGENT:
            lines.append(ChatLine("user", turn.question))
        # The end of a long answer goes first: without the names the agent forgets what it showed.
        behind = f"{_SHOWN}{', '.join(map(_label, products))}." if products else ""
        said = _allowed(turn.answer)[: max(0, MAX_LINE - len(behind) - 1)]
        if line := f"{said} {behind}".strip():
            lines.append(ChatLine("assistant", line))
    asked = tuple(turn.question for turn in turns if route(turn.question) is Route.AGENT)
    return Memory(tuple(lines), tuple(reversed(shown)), asked)


def _allowed(text: str) -> str:
    if text.startswith(_BY_CODE):
        return ""
    kept = " ".join(s for s in _SENTENCE.split(text.strip()) if route(s) is Route.AGENT)
    return kept if route(kept) is Route.AGENT else ""


def _label(product: Product) -> str:
    price = f" ({product.price_bdt} taka)" if product.price_bdt else ""
    return clean_text(product.display_name, 100) + price
