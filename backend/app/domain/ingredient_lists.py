"""The ingredient safety lists: every name that carries a safety tag.

Exclusion rules depend only on these constants, never on the explanation table, so they cannot
be empty or unloaded. DRAFT: no list is medically signed off (`signed_on` is empty). A name
missing from a list is not caught; the reviewer signs the lists as well as the rules.

Names are written already normalised (see ingredient_parser.normalise_name).
"""

from dataclasses import dataclass
from datetime import date

from app.domain.safety_outcome import IngredientTag

_T = IngredientTag


@dataclass(frozen=True)
class SafetyList:
    tag: IngredientTag
    names: frozenset[str]
    source: str
    signed_on: date | None = None


SAFETY_LISTS: tuple[SafetyList, ...] = (
    SafetyList(
        _T.RETINOID,
        frozenset(
            {
                "retinol",
                "retinal",
                "retinaldehyde",
                "retinyl palmitate",
                "retinyl acetate",
                "retinyl propionate",
                "retinyl linoleate",
                "retinyl retinoate",
                "hydroxypinacolone retinoate",
                "adapalene",
                "tazarotene",
                "trifarotene",
                "tretinoin",
                "retinoic acid",
                "isotretinoin",
            }
        ),
        "AAD retinoids https://www.aad.org/public/everyday-care/skin-care-secrets/anti-aging/"
        "retinoid-retinol; doc 05 (every form, including esters)",
    ),
    SafetyList(
        _T.EXFOLIATING_ACID,
        frozenset(
            {
                "glycolic acid",
                "lactic acid",
                "mandelic acid",
                "malic acid",
                "tartaric acid",
                "gluconolactone",
                "lactobionic acid",
            }
        ),
        "FDA alpha hydroxy acids https://www.fda.gov/cosmetics/cosmetic-ingredients/"
        "alpha-hydroxy-acids. Azelaic acid is not one (doc 05). Citric acid is left out because "
        "it is mostly a pH adjuster: for the reviewer",
    ),
    SafetyList(
        _T.SALICYLIC_ACID,
        frozenset(
            {
                "salicylic acid",
                "sodium salicylate",
                "betaine salicylate",
                "capryloyl salicylic acid",
                "salix alba bark extract",
                "salix nigra bark extract",
                "willow bark extract",
            }
        ),
        "Doc 05: salicylic acid, its common salts and willow bark",
    ),
    SafetyList(
        _T.HYDROQUINONE,
        frozenset({"hydroquinone"}),
        "FDA warning https://www.fda.gov/consumers/health-fraud-scams/"
        "fda-warns-consumers-skin-products-containing-mercury-andor-hydroquinone",
    ),
    SafetyList(
        _T.BENZOYL_PEROXIDE,
        frozenset({"benzoyl peroxide"}),
        "NHS benzoyl peroxide https://www.nhs.uk/medicines/benzoyl-peroxide/",
    ),
    SafetyList(
        _T.VITAMIN_C,
        frozenset(
            {
                "ascorbic acid",
                "sodium ascorbyl phosphate",
                "magnesium ascorbyl phosphate",
                "ascorbyl glucoside",
                "ascorbyl palmitate",
                "ethyl ascorbic acid",
                "3-o-ethyl ascorbic acid",
                "ascorbyl tetraisopalmitate",
                "tetrahexyldecyl ascorbate",
            }
        ),
        "Doc 05: vitamin C and its derivatives",
    ),
    SafetyList(
        _T.DRYING_CLEANSING_AGENT,
        frozenset(
            {
                "sodium lauryl sulfate",
                "sodium laureth sulfate",
                "ammonium lauryl sulfate",
                "ammonium laureth sulfate",
                "sodium c14-16 olefin sulfonate",
                "potassium myristate",
                "potassium laurate",
            }
        ),
        "Partly: AAD retinoids (dryness); careful default list of strong surfactants and soaps",
    ),
    SafetyList(
        _T.FRAGRANCE,
        frozenset(
            {
                "fragrance",
                "parfum",
                "perfume",
                "aroma",
                # The named EU fragrance allergens.
                "limonene",
                "linalool",
                "citronellol",
                "geraniol",
                "eugenol",
                "isoeugenol",
                "coumarin",
                "citral",
                "benzyl alcohol",
                "benzyl benzoate",
                "benzyl salicylate",
                "benzyl cinnamate",
                "cinnamal",
                "cinnamyl alcohol",
                "farnesol",
                "hexyl cinnamal",
                "hydroxycitronellal",
                "amyl cinnamal",
                "amylcinnamyl alcohol",
                "anise alcohol",
                "alpha-isomethyl ionone",
                "butylphenyl methylpropional",
                "evernia prunastri extract",
                "evernia furfuracea extract",
                "methyl 2-octynoate",
            }
        ),
        "EU Regulation 1223/2009 Annex III allergens; NHS contact dermatitis "
        "https://www.nhs.uk/conditions/contact-dermatitis/",
    ),
    SafetyList(
        _T.MINERAL_UV_FILTER,
        frozenset({"zinc oxide", "titanium dioxide"}),
        "AAD pregnancy https://www.aad.org/public/everyday-care/skin-care-secrets/routine/"
        "pregnancy-skin-care (mineral sunscreen)",
    ),
    SafetyList(
        _T.PREGNANCY_AVOID,
        frozenset(
            {
                "oxybenzone",
                "benzophenone-3",
                "octinoxate",
                "ethylhexyl methoxycinnamate",
                "homosalate",
                "avobenzone",
                "butyl methoxydibenzoylmethane",
                # For plants only the oil counts, never an extract (R-PREG-03).
                "rosemary oil",
                "rosemary leaf oil",
                "rosmarinus officinalis leaf oil",
                "rosmarinus officinalis oil",
                "sage oil",
                "salvia officinalis oil",
                "clary sage oil",
                "salvia sclarea oil",
                "jasmine oil",
                "jasminum officinale oil",
                "jasminum officinale flower oil",
                "juniper oil",
                "juniperus communis oil",
                "juniperus communis fruit oil",
                "bakuchiol",
            }
        ),
        "Careful default from shop and blog articles (doc 09, S-53 to S-57), not a health body",
    ),
    SafetyList(
        _T.PREGNANCY_PREFERRED,
        frozenset(
            {
                "azelaic acid",
                "niacinamide",
                "hyaluronic acid",
                "sodium hyaluronate",
                "hydrolyzed hyaluronic acid",
                "ascorbic acid",
                "sodium ascorbyl phosphate",
                "ascorbyl glucoside",
                "ethyl ascorbic acid",
                "3-o-ethyl ascorbic acid",
            }
        ),
        "Azelaic acid review https://pmc.ncbi.nlm.nih.gov/articles/PMC9823189/; the others: "
        "shop and blog articles (doc 09)",
    ),
)

LIST_BY_TAG: dict[IngredientTag, SafetyList] = {item.tag: item for item in SAFETY_LISTS}

# Strong actives (doc 05): retinoid, exfoliating acid, salicylic acid, benzoyl peroxide.
STRONG_ACTIVES: frozenset[IngredientTag] = frozenset(
    {_T.RETINOID, _T.EXFOLIATING_ACID, _T.SALICYLIC_ACID, _T.BENZOYL_PEROXIDE}
)
# "No targeted actives" also rules out hydroquinone (doc 05).
TARGETED_ACTIVES: frozenset[IngredientTag] = STRONG_ACTIVES | {_T.HYDROQUINONE}
ACIDS: frozenset[IngredientTag] = frozenset({_T.EXFOLIATING_ACID, _T.SALICYLIC_ACID})
DRYING: frozenset[IngredientTag] = frozenset(
    {_T.SALICYLIC_ACID, _T.BENZOYL_PEROXIDE, _T.DRYING_CLEANSING_AGENT}
)
