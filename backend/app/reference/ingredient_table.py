"""The ingredient explanation table (D-06, D-21): what an ingredient does, and a risk note with a
source. Explanation only: exclusions use the safety lists, never this table.

DRAFT: drafted on 2026-12-20 from the named sources, not signed by the reviewer (`signed_on` is
empty). Never written by the AI and never scraped from EWG, CosDNA or INCIDecoder.
Kept in code, like the safety rules (D-12), so it is versioned and always loaded.
"""

from dataclasses import dataclass, field
from datetime import date

COSING = "EU CosIng database https://ec.europa.eu/growth/tools-databases/cosing/"
AAD_RET = "https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/retinoid-retinol"
NHS_CD = "https://www.nhs.uk/conditions/contact-dermatitis/"
DRAFTED = date(2026, 12, 20)


@dataclass(frozen=True)
class IngredientInfo:
    name: str
    does: str
    source: str
    aliases: tuple[str, ...] = ()
    risk_note: str | None = None
    risk_source: str | None = None
    drafted_on: date = DRAFTED
    signed_on: date | None = None
    links: tuple[str, ...] = field(default=())


def _i(
    name: str, does: str, *aliases: str, risk: str | None = None, risk_source: str | None = None
) -> IngredientInfo:
    return IngredientInfo(name, does, COSING, aliases, risk, risk_source)


INGREDIENT_TABLE: tuple[IngredientInfo, ...] = (
    _i("Water", "The base that dissolves the other ingredients.", "Aqua"),
    _i("Glycerin", "Holds water in the skin (humectant)."),
    _i("Butylene Glycol", "Helps the product spread and holds water in the skin."),
    _i("Propanediol", "A solvent that also holds water in the skin."),
    _i("1,2-Hexanediol", "Holds water and helps keep the product fresh."),
    _i("Niacinamide", "A form of vitamin B3; supports the skin barrier and evens tone."),
    _i(
        "Sodium Hyaluronate",
        "Holds water in the skin (a form of hyaluronic acid).",
        "Hyaluronic Acid",
        "Hydrolyzed Hyaluronic Acid",
    ),
    _i("Panthenol", "A form of vitamin B5; soothes and holds water."),
    _i("Allantoin", "Soothes the skin."),
    _i("Centella Asiatica Extract", "A plant extract used to soothe the skin.", "Cica"),
    _i("Madecassoside", "A compound from centella, used to soothe the skin."),
    _i("Ceramide NP", "A lipid that is part of the skin barrier.", "Ceramide 3"),
    _i("Squalane", "A light oil that softens the skin (emollient)."),
    _i("Dimethicone", "A silicone that smooths the skin and locks in moisture."),
    _i("Cetearyl Alcohol", "A fatty alcohol that thickens and softens; not a drying alcohol."),
    _i("Snail Secretion Filtrate", "Snail mucin; used to hold water and soothe.", "Snail Mucin"),
    _i(
        "Zinc Oxide",
        "A mineral UV filter (sunscreen).",
        risk="May leave a white cast. Often preferred in pregnancy.",
        risk_source="AAD https://www.aad.org/public/everyday-care/skin-care-secrets/routine/"
        "pregnancy-skin-care",
    ),
    _i("Titanium Dioxide", "A mineral UV filter (sunscreen)."),
    _i(
        "Retinol",
        "A vitamin A form (retinoid) that speeds up skin renewal.",
        risk="Can cause dryness and irritation; use sunscreen. Avoided in pregnancy.",
        risk_source=f"AAD {AAD_RET}",
    ),
    _i(
        "Retinal",
        "A vitamin A form (retinoid), stronger than retinol.",
        "Retinaldehyde",
        risk="Can cause dryness and irritation; use sunscreen. Avoided in pregnancy.",
        risk_source=f"AAD {AAD_RET}",
    ),
    _i(
        "Salicylic Acid",
        "A beta hydroxy acid that clears pores (BHA).",
        "BHA",
        risk="Can dry the skin; use sunscreen.",
        risk_source="NHS acne https://www.nhs.uk/conditions/acne/treatment/",
    ),
    _i(
        "Glycolic Acid",
        "An alpha hydroxy acid that exfoliates (AHA).",
        risk="Makes skin more sensitive to the sun; use sunscreen.",
        risk_source="FDA https://www.fda.gov/cosmetics/cosmetic-ingredients/alpha-hydroxy-acids",
    ),
    _i(
        "Lactic Acid",
        "A mild alpha hydroxy acid that exfoliates (AHA).",
        risk="Makes skin more sensitive to the sun; use sunscreen.",
        risk_source="FDA https://www.fda.gov/cosmetics/cosmetic-ingredients/alpha-hydroxy-acids",
    ),
    _i(
        "Azelaic Acid",
        "Calms redness and helps with spots and dark marks.",
        risk="May sting at first.",
        risk_source="Review https://pmc.ncbi.nlm.nih.gov/articles/PMC9823189/",
    ),
    _i(
        "Ascorbic Acid",
        "Vitamin C; an antioxidant that brightens.",
        "Vitamin C",
        risk="Can sting on sensitive skin.",
        risk_source=COSING,
    ),
    _i(
        "Benzoyl Peroxide",
        "Kills acne bacteria.",
        risk="Can dry and bleach fabric; start slowly.",
        risk_source="NHS https://www.nhs.uk/medicines/benzoyl-peroxide/",
    ),
    _i(
        "Tea Tree Leaf Oil",
        "A plant oil used for spots.",
        "Melaleuca Alternifolia Leaf Oil",
        risk="A known cause of allergic reactions.",
        risk_source=f"NHS contact dermatitis {NHS_CD}",
    ),
    _i(
        "Fragrance",
        "Adds scent.",
        "Parfum",
        "Perfume",
        risk="One of the most common causes of skin allergy.",
        risk_source=f"NHS contact dermatitis {NHS_CD}",
    ),
    _i(
        "Limonene",
        "A scent ingredient (named EU fragrance allergen).",
        risk="Can cause allergic reactions in some people.",
        risk_source=f"NHS contact dermatitis {NHS_CD}",
    ),
    _i(
        "Linalool",
        "A scent ingredient (named EU fragrance allergen).",
        risk="Can cause allergic reactions in some people.",
        risk_source=f"NHS contact dermatitis {NHS_CD}",
    ),
    _i("Phenoxyethanol", "A preservative that keeps the product free of germs."),
    _i("Ethylhexylglycerin", "Softens the skin and supports the preservative."),
    _i("Adenosine", "Used for its smoothing effect on fine lines."),
    _i(
        "Sodium Lauryl Sulfate",
        "A strong cleansing agent (surfactant).",
        "SLS",
        risk="Can dry and irritate the skin.",
        risk_source=f"NHS contact dermatitis {NHS_CD}",
    ),
    _i(
        "Bakuchiol",
        "A plant compound sometimes used like a gentle retinol.",
        risk="On SkinWise's pregnancy avoid list (careful default).",
        risk_source="Shop and blog articles (doc 09, S-53 to S-57)",
    ),
)

LOOKUP_LINKS = (
    ("INCIDecoder", "https://incidecoder.com/"),
    ("CosDNA", "https://www.cosdna.com/"),
    ("EWG Skin Deep", "https://www.ewg.org/skindeep/"),
)
