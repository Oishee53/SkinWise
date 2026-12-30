"""Finding a product by the words a person uses. Names are real ones from the catalogue."""

from uuid import uuid4

import pytest

from app.domain.product import Product
from app.domain.product_search import match_words, names_in, shortened_in
from app.domain.routine_rules import Category

C = Category


def item(name: str, brand: str, category: Category) -> Product:
    return Product(
        uuid4(), f"https://x.example/{name}", name, brand, category, 500, True, None, None, None
    )


BIRCH = item("ROUND LAB Birch Juice Moisturizing Sun Cream 50ml", "Round Lab", C.SUNSCREEN)
BIRCH_STICK = item(
    "ROUND LAB Birch Juice Moisturising Sun Stick SPF50+ PA++++19g", "Round Lab", C.SUNSCREEN
)
UV = item("3W Clinic Intensive UV Sunblock Cream SPF50+ Pa+++ 70ml", "3W Clinic", C.SUNSCREEN)
FOAM = item("3W Clinic Charcoal Cleansing Foam 100ml", "3W Clinic", C.CLEANSER)
STICK = item(
    "Skin1004 Madagascar Centella Hyalu-cica Silky-fit Sun Stick spf50+ PA++++ 7g",
    "Skin1004",
    C.SUNSCREEN,
)
B5 = item("Cos De BAHA Vitamin B5 4% + Hyaluronic Acid Serum 30ml (HP)", "Cos De BAHA", C.TARGETED)
SNAIL = item("Advanced Snail 96 Mucin Power Essence 100ml", "COSRX", C.TARGETED)
RICE = item("I’m From Rice Sunscreen SPF 50+ PA++++ – 50ml", "I'm From", C.SUNSCREEN)
COXIR = item("Brown Rice Ceramide Sunscreen SPF50+ PA+++ 50ml", "Coxir", C.SUNSCREEN)
VITA = item("Tiam Vita B3 Source Serum 40ml", "Tiam", C.TARGETED)
ALL = [COXIR, BIRCH_STICK, BIRCH, UV, FOAM, STICK, B5, SNAIL, RICE, VITA]


@pytest.mark.parametrize(
    "words",
    [
        "Round Lab toner",
        "COSRX sunscreen",
        "3W Clinic retinol serum",
        "Birch Juice cleanser",
        "sunscreen",
        "the best cream",
        "serum",
        "",
        "???",
    ],
)
def test_a_product_we_do_not_have_is_not_guessed(words: str) -> None:
    assert match_words(words, ALL) == []


@pytest.mark.parametrize(
    ("words", "wanted"),
    [
        ("Round Lab Birch Juice sunscreen", BIRCH),
        ("birch juice sunscreen from Round Lab", BIRCH),
        ("roundlab birch juice sun cream", BIRCH),
        ("Round Lab birch juice stick", BIRCH_STICK),
        ("3W Clinic sunscreen", UV),
        ("the 3W Clinic one with charcoal", FOAM),
        ("3w clinic face wash", FOAM),
        ("skin 1004 sun stick", STICK),
        ("Skin1004 centela sunscreen", STICK),
        ("cosrx snail serum", SNAIL),
        ("snail mucin cosrx", SNAIL),
        ("I'm from rice sunscreen", RICE),
        ("rice sunscreen from coxir", COXIR),
        ("tiam vitamin b3", VITA),
        ("cos de baha hyaluronic serum", B5),
    ],
)
def test_other_words_another_order_and_small_typos_still_find_it(
    words: str, wanted: Product
) -> None:
    assert match_words(words, ALL)[0] is wanted


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("Try the 3W Clinic Intensive UV Sunblock Cream SPF 50+ (480 BDT).", [UV]),
        ("Skin1004 Madagascar Centella Hyalu‑cica Silky‑fit Sun Stick SPF 50+ is small.", [STICK]),
        ("Cos De BAHA Vitamin B5 + Hyaluronic Acid Serum adds moisture.", [B5]),
        ("I’m From Rice Sunscreen and COSRX Advanced Snail 96 Mucin Power Essence.", [SNAIL, RICE]),
        ("A sun stick from a Korean brand.", []),
    ],
)
def test_a_product_is_recognised_in_an_answer_without_its_size_or_spf(
    text: str, wanted: list[Product]
) -> None:
    assert [p for p in ALL if p in names_in(text, ALL)] == wanted


def test_a_longer_name_does_not_also_count_as_the_shorter_one() -> None:
    short = item("Rice Cream", "Mild Lab", C.MOISTURISER)
    long = item("Rice Cream Rich 50ml", "Mild Lab", C.MOISTURISER)
    assert names_in("The Mild Lab Rice Cream Rich is thicker.", [short, long]) == [long]
    assert names_in("Mild Lab Rice Cream or Mild Lab Rice Cream Rich?", [short, long]) == [
        long,
        short,
    ]


ABIB = item("Deep Clean Foam Cleanser Sedum Hyaluron Foam 150ml", "Abib", C.CLEANSER)
FOAM = item("Hyaluronic Acid Low-pH Cleansing Foam 150ml", "Isntree", C.CLEANSER)
STICKY = item("Hyaluronic Acid Airy Sun Stick SPF50+ 22g", "Isntree", C.SUNSCREEN)


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("Abib Deep Clean Foam Cleanser (1500 BDT) is one.", [ABIB]),
        ("Isntree Hyaluronic Acid Serum is another product.", []),
        ("Isntree Hyaluronic Acid Airy Sun Stick did not pass.", []),
        ("Abib is a brand.", []),
    ],
)
def test_a_shortened_name_counts_when_it_says_enough(text: str, wanted: list[Product]) -> None:
    assert shortened_in(text, [ABIB, FOAM], [STICKY]) == wanted


def test_a_short_name_that_fits_two_products_is_not_guessed() -> None:
    other = item("Deep Clean Foam Cleanser Heartleaf Foam 150ml", "Abib", C.CLEANSER)
    assert shortened_in("Abib Deep Clean Foam Cleanser is one.", [ABIB, other], []) == []
    assert shortened_in("Abib Deep Clean Foam Cleanser is one.", [ABIB], [other]) == []


@pytest.mark.parametrize(
    ("brand", "name"),
    [
        ("Carenel", "CARE:Nel Cica Cream"),
        ("W.Skin Laboratory", "W. Skin Laboratory Tone Up Cream"),
        ("Mary&May", "Mary & May Gel Cream"),
    ],
)
def test_the_brand_is_not_written_twice(brand: str, name: str) -> None:
    assert item(name, brand, C.MOISTURISER).display_name == name
