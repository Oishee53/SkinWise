"""The pick-list for the avoid list. DRAFT: the medical reviewer has not checked these names.

An avoid entry is "recognised" only if it is on this list (spaces and capitals ignored). Feature B
widens it to the full ingredient name lists and their synonyms.
"""

COMMON_ALLERGENS: tuple[str, ...] = (
    "Fragrance",
    "Essential oils",
    "Alcohol denat.",
    "Lanolin",
    "Parabens",
    "Sulfates (SLS)",
    "Propylene glycol",
    "Benzyl alcohol",
    "Methylisothiazolinone",
    "Formaldehyde releasers",
    "Cocamidopropyl betaine",
    "Nickel",
    "Nut oils (almond, peanut)",
    "Soy",
)
