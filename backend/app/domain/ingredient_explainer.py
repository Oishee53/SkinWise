"""Label names to explanations (slice 4e). Unknown names say "no verified information"; nothing
is guessed. Safety tags always come from the safety lists, even for names not in the table."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.ingredient_matcher import avoid_hits, tags_for
from app.domain.ingredient_parser import name_variants, normalise_name
from app.reference.ingredient_table import INGREDIENT_TABLE, IngredientInfo

NO_INFO = "No verified information."

_BY_KEY: dict[str, IngredientInfo] = {}
for _info in INGREDIENT_TABLE:
    for _key in (_info.name, *_info.aliases):
        _BY_KEY[normalise_name(_key)] = _info


def find_info(name: str) -> IngredientInfo | None:
    for variant in sorted(name_variants(name), key=len, reverse=True):
        if variant in _BY_KEY:
            return _BY_KEY[variant]
    return None


@dataclass(frozen=True)
class ExplainedIngredient:
    label_name: str
    does: str
    known: bool
    risk_note: str | None
    risk_source: str | None
    source: str | None
    tags: tuple[str, ...]
    on_avoid_list: bool


def explain(names: Sequence[str], avoid_texts: Sequence[str]) -> list[ExplainedIngredient]:
    """Every ingredient in label order."""
    hits = set(avoid_hits(avoid_texts, names))
    explained = []
    for name in names:
        info = find_info(name)
        explained.append(
            ExplainedIngredient(
                label_name=name,
                does=info.does if info else NO_INFO,
                known=info is not None,
                risk_note=info.risk_note if info else None,
                risk_source=info.risk_source if info else None,
                source=info.source if info else None,
                tags=tuple(sorted(tag.value for tag in tags_for(name))),
                on_avoid_list=name in hits,
            )
        )
    return explained
