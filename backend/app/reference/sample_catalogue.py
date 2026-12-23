"""SAMPLE catalogue for PRODUCT_SOURCE=fake: local development, tests and the e2e journeys.

These are NOT real shop records. Product names are generic, ingredient lists are typical for
the kind of product and prices are made up (BDT). The app labels every sample product as sample
data and shows no shop link for it. The real catalogue comes from the Skinnora fetcher.
"""

from dataclasses import dataclass

from app.domain.routine_rules import Category

SAMPLE_URL_PREFIX = "sample://"


@dataclass(frozen=True)
class SampleProduct:
    slug: str
    brand: str
    name: str
    category: Category
    price_bdt: int | None
    in_stock: bool
    ingredients: str | None  # the label text as a shop would show it; None: no list


_GENTLE_BASE = "Water, Glycerin, Butylene Glycol, 1,2-Hexanediol"
C, M, S, T = Category.CLEANSER, Category.MOISTURISER, Category.SUNSCREEN, Category.TARGETED

SAMPLE_PRODUCTS: tuple[SampleProduct, ...] = (
    # Cleansers
    SampleProduct(
        "gentle-gel-cleanser",
        "COSRX",
        "Gentle Gel Cleanser",
        C,
        1150,
        True,
        f"{_GENTLE_BASE}, Cocamidopropyl Betaine, Sodium Cocoyl Glycinate, Panthenol, "
        "Allantoin, Citric Acid",
    ),
    SampleProduct(
        "low-ph-foam-cleanser",
        "Round Lab",
        "Low pH Foam Cleanser",
        C,
        1350,
        True,
        f"{_GENTLE_BASE}, Potassium Cocoyl Glycinate, Lauryl Hydroxysultaine, Centella Asiatica "
        "Extract, Betaine, Sodium Chloride",
    ),
    SampleProduct(
        "rice-cream-cleanser",
        "Beauty of Joseon",
        "Rice Cream Cleanser",
        C,
        1250,
        True,
        f"{_GENTLE_BASE}, Oryza Sativa (Rice) Bran Extract, Glyceryl Stearate, Stearic Acid, "
        "Potassium Hydroxide, Ceramide NP, Parfum",
    ),
    SampleProduct(
        "bha-daily-cleanser",
        "Some By Mi",
        "BHA Daily Cleanser",
        C,
        1100,
        True,
        f"{_GENTLE_BASE}, Sodium Laureth Sulfate, Salicylic Acid, Tea Tree Leaf Extract, "
        "Niacinamide, Citric Acid",
    ),
    SampleProduct(
        "milky-cleansing-lotion",
        "Illiyoon",
        "Milky Cleansing Lotion",
        C,
        990,
        True,
        f"{_GENTLE_BASE}, Caprylic/Capric Triglyceride, Ceramide NP, Glyceryl Glucoside, Panthenol",
    ),
    SampleProduct(
        "aha-glow-wash",
        "Some By Mi",
        "AHA Glow Wash",
        C,
        1200,
        False,
        f"{_GENTLE_BASE}, Sodium Cocoyl Isethionate, Glycolic Acid, Lactic Acid, Niacinamide",
    ),
    SampleProduct(
        "calming-water-cleanser",
        "Isntree",
        "Calming Water Cleanser",
        C,
        1450,
        True,
        f"{_GENTLE_BASE}, Decyl Glucoside, Centella Asiatica Leaf Water, Madecassoside, "
        "Allantoin, Beta-Glucan",
    ),
    SampleProduct(
        "deep-pore-cleanser",
        "Innisfree",
        "Deep Pore Cleanser",
        C,
        950,
        True,
        f"{_GENTLE_BASE}, Sodium Lauryl Sulfate, Kaolin, Volcanic Ash, Fragrance",
    ),
    # Moisturisers
    SampleProduct(
        "barrier-cream",
        "Illiyoon",
        "Barrier Cream",
        M,
        1650,
        True,
        f"{_GENTLE_BASE}, Caprylic/Capric Triglyceride, Ceramide NP, Cholesterol, Squalane, "
        "Panthenol, Allantoin",
    ),
    SampleProduct(
        "light-gel-cream",
        "Isntree",
        "Light Gel Cream",
        M,
        1550,
        True,
        f"{_GENTLE_BASE}, Sodium Hyaluronate, Centella Asiatica Extract, Panthenol, Betaine, "
        "Carbomer",
    ),
    SampleProduct(
        "snail-repair-emulsion",
        "COSRX",
        "Snail Repair Emulsion",
        M,
        1750,
        True,
        "Snail Secretion Filtrate, Betaine, Butylene Glycol, 1,2-Hexanediol, Sodium Hyaluronate, "
        "Panthenol, Arginine, Allantoin",
    ),
    SampleProduct(
        "ceramide-rich-cream",
        "Aestura",
        "Ceramide Rich Cream",
        M,
        2400,
        True,
        f"{_GENTLE_BASE}, Hydrogenated Polydecene, Ceramide NP, Cholesterol, Phytosphingosine, "
        "Squalane, Shea Butter",
    ),
    SampleProduct(
        "water-sleeping-cream",
        "Laneige",
        "Water Gel Cream",
        M,
        2600,
        True,
        f"{_GENTLE_BASE}, Trehalose, Sodium Hyaluronate, Squalane, Parfum, Limonene, Linalool",
    ),
    SampleProduct(
        "niacinamide-moisturiser",
        "Round Lab",
        "Niacinamide Moisturiser",
        M,
        1700,
        True,
        f"{_GENTLE_BASE}, Niacinamide, Squalane, Ceramide NP, Panthenol, Adenosine",
    ),
    SampleProduct(
        "retinol-night-cream",
        "Innisfree",
        "Retinol Night Cream",
        M,
        2200,
        True,
        f"{_GENTLE_BASE}, Caprylic/Capric Triglyceride, Retinol, Bakuchiol, Squalane, Ceramide NP",
    ),
    SampleProduct(
        "rich-honey-cream",
        "Heimish",
        "Rich Moisture Cream",
        M,
        1950,
        False,
        f"{_GENTLE_BASE}, Shea Butter, Squalane, Ceramide NP, Honey Extract",
    ),
    # Sunscreens
    SampleProduct(
        "rice-probiotic-sunscreen",
        "Beauty of Joseon",
        "Rice Sunscreen SPF50+",
        S,
        1650,
        True,
        f"{_GENTLE_BASE}, Ethylhexyl Triazone, Bis-Ethylhexyloxyphenol Methoxyphenyl Triazine, "
        "Diethylamino Hydroxybenzoyl Hexyl Benzoate, Oryza Sativa (Rice) Extract, Niacinamide",
    ),
    SampleProduct(
        "mineral-sun-milk",
        "Round Lab",
        "Mineral Sun Milk SPF50",
        S,
        1850,
        True,
        f"{_GENTLE_BASE}, Zinc Oxide, Titanium Dioxide, Caprylic/Capric Triglyceride, "
        "Panthenol, Centella Asiatica Extract",
    ),
    SampleProduct(
        "aqua-sun-gel",
        "Isntree",
        "Aqua Sun Gel SPF50+",
        S,
        1500,
        True,
        f"{_GENTLE_BASE}, Ethylhexyl Methoxycinnamate, Ethylhexyl Triazone, Sodium "
        "Hyaluronate, Panthenol",
    ),
    SampleProduct(
        "tone-up-sun-cream",
        "Etude",
        "Tone Up Sun Cream SPF50",
        S,
        1300,
        True,
        f"{_GENTLE_BASE}, Titanium Dioxide, Ethylhexyl Methoxycinnamate, Parfum, Linalool",
    ),
    SampleProduct(
        "centella-sun-fluid",
        "Skin1004",
        "Centella Sun Fluid SPF50+",
        S,
        1750,
        True,
        f"{_GENTLE_BASE}, Centella Asiatica Extract, Ethylhexyl Triazone, Bis-Ethylhexyloxyphenol "
        "Methoxyphenyl Triazine, Madecassoside",
    ),
    SampleProduct(
        "mild-zinc-sunscreen",
        "Purito",
        "Mild Zinc Sunscreen SPF50",
        S,
        2100,
        True,
        f"{_GENTLE_BASE}, Zinc Oxide, Squalane, Panthenol, Allantoin",
    ),
    SampleProduct(
        "daily-sun-stick",
        "Abib",
        "Daily Sun Stick SPF50",
        S,
        None,
        True,
        "Ethylhexyl Methoxycinnamate, Ethylhexyl Salicylate, Microcrystalline Wax, Squalane",
    ),
    # Targeted products
    SampleProduct(
        "niacinamide-serum",
        "Some By Mi",
        "Niacinamide 10% Serum",
        T,
        1350,
        True,
        f"{_GENTLE_BASE}, Niacinamide, Zinc PCA, Panthenol, Sodium Hyaluronate",
    ),
    SampleProduct(
        "bha-blackhead-liquid",
        "COSRX",
        "BHA Liquid 2%",
        T,
        1650,
        True,
        "Salix Alba (Willow) Bark Water, Butylene Glycol, Betaine Salicylate, Niacinamide, "
        "1,2-Hexanediol, Sodium Hydroxide",
    ),
    SampleProduct(
        "aha-toner",
        "Some By Mi",
        "AHA Clear Toner",
        T,
        1450,
        True,
        f"{_GENTLE_BASE}, Glycolic Acid, Lactic Acid, Niacinamide, Centella Asiatica Extract",
    ),
    SampleProduct(
        "retinal-serum",
        "Isntree",
        "Retinal Night Serum",
        T,
        2300,
        True,
        f"{_GENTLE_BASE}, Retinal, Squalane, Ceramide NP, Panthenol, Tocopherol",
    ),
    SampleProduct(
        "vitamin-c-drops",
        "Klairs",
        "Vitamin C Drops",
        T,
        1900,
        True,
        f"{_GENTLE_BASE}, Ascorbic Acid, Centella Asiatica Extract, Sodium Hyaluronate",
    ),
    SampleProduct(
        "azelaic-cream",
        "Purito",
        "Azelaic Acid Cream 10%",
        T,
        1750,
        True,
        f"{_GENTLE_BASE}, Azelaic Acid, Panthenol, Allantoin, Squalane",
    ),
    SampleProduct(
        "propolis-light-ampoule",
        "COSRX",
        "Propolis Light Ampoule",
        T,
        1850,
        True,
        "Propolis Extract, Butylene Glycol, Glycerin, Betaine, Panthenol, Sodium Hyaluronate",
    ),
    SampleProduct(
        "hyaluronic-acid-serum",
        "Isntree",
        "Hyaluronic Acid Serum",
        T,
        1400,
        True,
        f"{_GENTLE_BASE}, Sodium Hyaluronate, Hydrolyzed Hyaluronic Acid, Panthenol, Betaine",
    ),
    SampleProduct(
        "peptide-serum",
        "Anua",
        "Peptide Firming Serum",
        T,
        2100,
        True,
        f"{_GENTLE_BASE}, Palmitoyl Tripeptide-1, Acetyl Hexapeptide-8, Adenosine, Squalane",
    ),
    SampleProduct(
        "tranexamic-serum",
        "Anua",
        "Tranexamic Acid Serum",
        T,
        2000,
        True,
        f"{_GENTLE_BASE}, Tranexamic Acid, Niacinamide, Arbutin, Panthenol",
    ),
    SampleProduct(
        "mystery-brightening-essence",
        "Benton",
        "Brightening Essence",
        T,
        1600,
        True,
        None,
    ),
)


def sample_url(product: SampleProduct) -> str:
    return f"{SAMPLE_URL_PREFIX}{product.slug}"
