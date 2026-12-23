"""A deterministic stand-in for Claude (LLM_PROVIDER=fake). Tests and the local stack use it, so
no test ever calls the real AI. The e2e test tools can switch it to "down" to show fallbacks."""

import re
from typing import ClassVar

from app.domain.reaction_rules import KEYWORDS, Onset, Symptom
from app.services.ports import (
    ComposeAnswer,
    ComposeRequest,
    LlmUnavailable,
    ReactionReadAnswer,
    ReactionReadRequest,
    ShortlistAnswer,
    ShortlistRequest,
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

    def read_reaction(self, request: ReactionReadRequest) -> ReactionReadAnswer:
        self._check()
        text = request.message.casefold()
        symptoms = tuple(s.value for s, words in _SYMPTOM_WORDS.items() if _has(text, words))
        signs = tuple(sign for sign, words in KEYWORDS.items() if _has(text, words))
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


def _has(text: str, words: tuple[str, ...]) -> bool:
    return any(word in text for word in words)
