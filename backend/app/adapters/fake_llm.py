"""A deterministic stand-in for Claude (LLM_PROVIDER=fake). Tests and the local stack use it, so
no test ever calls the real AI. The e2e test tools can switch it to "down" to show fallbacks."""

import json
import re
from typing import ClassVar

from app.domain.compatibility import REPEATS, RawNote
from app.domain.reaction_rules import Onset, Symptom
from app.domain.warning_words import keyword_signs
from app.services.ports import (
    AgentRequest,
    AgentTurn,
    CompatibilityAnswer,
    CompatibilityRequest,
    ComposeAnswer,
    ComposeRequest,
    LlmUnavailable,
    ReactionReadAnswer,
    ReactionReadRequest,
    ShortlistAnswer,
    ShortlistRequest,
    ToolCall,
)

_SYMPTOM_WORDS: dict[Symptom, tuple[str, ...]] = {
    Symptom.STINGING: ("sting",),
    Symptom.REDNESS: ("red",),
    Symptom.ITCHING: ("itch",),
    Symptom.BURNING: ("burn",),
    Symptom.DRYNESS: ("dry", "flak", "tight"),
    Symptom.BREAKOUTS: ("breakout", "broke out", "pimple", "spots", "acne"),
}
_ONSET_WORDS: dict[Onset, tuple[str, ...]] = {
    Onset.MINUTES: ("minute", "right away", "immediately"),
    Onset.HOURS: ("hour",),
    Onset.DAYS: ("day", "week"),
}
_CATEGORY_WORDS = {
    "SUNSCREEN": ("sun",),
    "CLEANSER": ("cleanser", "face wash"),
    "MOISTURISER": ("moistur", "cream"),
    "TARGETED": ("serum", "acid", "treatment"),
}
_PRICE = re.compile(r"(\d{3,5}) ?(?:taka|tk|bdt)")
_STRENGTH = re.compile(r"\b([1-5])\s*(?:/|out of)\s*5\b")


class FakeLlm:
    down: ClassVar[bool] = False

    @classmethod
    def set_down(cls, down: bool) -> None:
        cls.down = down

    def _check(self) -> None:
        if FakeLlm.down:
            raise LlmUnavailable("fake ai is down")

    def shortlist(self, request: ShortlistRequest) -> ShortlistAnswer:
        self._check()
        skin = request.skin.get("skin_type", "your")
        goal = request.skin.get("top_goal", "").replace("_", " ")
        ids = tuple(c.id for c in request.candidates)
        explanations = {
            c.id: (f"Light enough for {skin} skin and fits your goal: {goal}.", None)
            for c in request.candidates[:3]
        }
        return ShortlistAnswer(ranked_ids=ids, explanations=explanations)

    def compose(self, request: ComposeRequest) -> ComposeAnswer:
        self._check()
        picks = {cat: cands[0].id for cat, cands in request.top_by_category.items() if cands}
        return ComposeAnswer(picks=picks, why_together="These products are gentle together.")

    def compare(self, request: CompatibilityRequest) -> CompatibilityAnswer:
        """Reports the first ingredient a suggested product shares with a product in use."""
        self._check()
        suggested = [p for p in request.products if not p.in_use]
        return CompatibilityAnswer(
            tuple(
                RawNote(item.id, other.id, REPEATS, name)
                for item in suggested
                for other in request.products
                if other.in_use
                for name in item.names
                if name in other.names
            )
        )

    def read_reaction(self, request: ReactionReadRequest) -> ReactionReadAnswer:
        self._check()
        text = request.message.casefold()
        symptoms = tuple(s.value for s, words in _SYMPTOM_WORDS.items() if _has(text, words))
        signs = keyword_signs(text)
        onset = next((o.value for o, words in _ONSET_WORDS.items() if _has(text, words)), None)
        matches = [
            item_id
            for item_id, name in request.products
            if any(len(w) > 3 and w in text for w in name.casefold().split())
        ]
        strength = _STRENGTH.search(text)
        return ReactionReadAnswer(
            item_id=matches[0] if len(matches) == 1 else None,
            symptoms=symptoms,
            warning_signs=signs,
            onset=onset,
            strength=int(strength.group(1)) if strength else None,
            eased_after_washing=True if "wash" in text and "better" in text else None,
            off_topic=not symptoms and not signs and not matches,
        )

    def next_step(self, request: AgentRequest) -> AgentTurn:
        """Looks at the routine, searches once, then answers with the first two products."""
        self._check()
        text = request.conversation[-1].text.casefold()
        category = next((c for c, words in _CATEGORY_WORDS.items() if _has(text, words)), None)
        if "routine" in text:
            return _tool("build_routine")
        if category is None:
            return _tool("give_answer", text="Which type of product do you want?")
        if not request.steps:
            return _tool("look_at_my_routine")
        if len(request.steps) == 1:
            price = _PRICE.search(text)
            limit = {"max_price_bdt": int(price.group(1))} if price else {}
            return _tool("find_products", category=category, **limit)
        found = json.loads(request.steps[-1].result).get("products", [])
        numbers = [product["number"] for product in found[:2]]
        words = "These fit your skin and your budget." if numbers else "Nothing passed the checks."
        return _tool("give_answer", text=words, product_numbers=numbers)


def _tool(name: str, **arguments: object) -> AgentTurn:
    return AgentTurn(ToolCall("fake", name, json.dumps(arguments)), None)


def _has(text: str, words: tuple[str, ...]) -> bool:
    return any(word in text for word in words)
