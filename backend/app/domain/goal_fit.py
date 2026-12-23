"""Which targeted products follow the user's top goal (slice 5a). Ordering help only: it never
lets an excluded product back in. DRAFT mapping for the reviewer."""

from app.domain.ingredient_parser import normalise_name
from app.domain.product import Product
from app.domain.skin_profile import Concern

_GOAL_WORDS: dict[Concern, tuple[str, ...]] = {
    Concern.BREAKOUTS: ("salicylic", "benzoyl peroxide", "azelaic", "niacinamide", "tea tree"),
    Concern.DARK_MARKS: ("ascorb", "niacinamide", "azelaic", "arbutin", "tranexamic"),
    Concern.DRYNESS: ("hyaluron", "ceramide", "panthenol", "squalane"),
    Concern.OILINESS: ("niacinamide", "salicylic", "zinc pca"),
    Concern.UNEVEN_DULL: ("ascorb", "niacinamide", "glycolic", "lactic", "arbutin"),
    Concern.FINE_LINES: ("retin", "peptide", "adenosine", "bakuchiol"),
    Concern.SUN_PROTECTION: ("ascorb", "niacinamide", "tocopherol"),
}


def follows_goal(product: Product, goal: Concern) -> bool:
    words = _GOAL_WORDS[goal]
    names = [normalise_name(name) for name in product.ingredients or ()]
    return any(word in name for name in names for word in words)
