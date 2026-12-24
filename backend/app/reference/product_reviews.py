"""What buyers said about a product, and its page at a second shop. Written and checked by hand.

Read on 2026-12-24 on the public review pages of one UK Korean-skincare shop. Summaries are in our
own words, without names. Paid-for (incentivised) reviews are left out. Most reviews there are
very positive, so the complaints were looked for on purpose. Reviews never change the safety
filter or the order of results, and the AI never writes them (docs, feature 25).
"""

from dataclasses import dataclass
from datetime import date

from app.domain.url_guard import is_allowed_url

READ_ON = date(2026, 12, 24)
MAX_SUMMARY = 200
_PAGE = "https://www.reviews.co.uk/product-reviews/store/skinsider-co-uk/"
_OTHER_SHOP = "https://skincarebd.com/product/"


@dataclass(frozen=True)
class Note:
    summary: str
    verified: bool = True  # the review site confirmed that this person bought it

    def __post_init__(self) -> None:
        if not self.summary.strip() or len(self.summary) > MAX_SUMMARY:
            raise ValueError("a summary is needed, and must be short")


@dataclass(frozen=True)
class ProductReviews:
    source: str  # the product's code on the review pages
    liked: tuple[Note, ...] = ()
    disliked: tuple[Note, ...] = ()

    def __post_init__(self) -> None:
        if not self.source:
            raise ValueError("reviews need a source page")
        if not self.liked and not self.disliked:
            raise ValueError("reviews need at least one note")


@dataclass(frozen=True)
class ShownNote:
    liked: bool
    who: str
    summary: str
    url: str


_BY_PRODUCT = {
    "cosrx-salicylic-acid-daily-gentle-cleanser-150ml": ProductReviews(
        "CSRX002",
        liked=(Note("Used it every day for over a year. Skin feels clean but not dry."),),
        disliked=(
            Note("Too harsh for their oily skin. It left the skin feeling tight.", verified=False),
        ),
    ),
    "cosrx-low-ph-good-morning-gel-cleanser-150ml": ProductReviews(
        "CSRX001",
        liked=(Note("Gentle. Skin feels clean and fresh, not tight."),),
        disliked=(
            Note("Did not like the strong tea tree smell, and skin felt stripped.", verified=False),
            Note("Skin became dry and sensitive after 4 to 5 days.", verified=False),
        ),
    ),
    "purito-seoul-mighty-bamboo-panthenol-cleanser-150ml": ProductReviews(
        "PUR065", liked=(Note("Low foam, rinses off fully and does not leave the skin tight."),)
    ),
    "skin1004-madagascar-centella-poremizing-deep-cleansing-foam-125ml": ProductReviews(
        "SKI0032",
        liked=(Note("Cleans well, and pores looked smaller."),),
        disliked=(Note("Left the face a bit tight, and the smell is quite strong."),),
    ),
    "beauty-of-joseon-dynasty-cream-50g": ProductReviews(
        "BOJ0008",
        liked=(Note("Silky, not greasy, and no irritation in the first week."),),
        disliked=(
            Note("Left a slightly sticky feeling, even some minutes after use.", verified=False),
        ),
    ),
    "cosrx-advanced-snail-92-all-in-one-cream-100g": ProductReviews(
        "CSRX008",
        liked=(Note("Used it for years. Keeps the skin soft, and a jar lasts long."),),
        disliked=(
            Note("Thick, but it made their skin dry."),
            Note(
                "Had burning, redness and some breakouts. Used it with another product.",
                verified=False,
            ),
        ),
    ),
    "cosrx-oil-free-ultra-moisturizing-lotion-with-birch-sap-100ml": ProductReviews(
        "CSRX011",
        liked=(Note("Very moisturising, and left the skin smooth."),),
        disliked=(Note("Had a bad reaction and a rash on sensitive skin.", verified=False),),
    ),
    "dr-althea-345-relief-cream-50ml": ProductReviews(
        "DRA006", liked=(Note("Very hydrating and sinks in well. Good for day and night."),)
    ),
    "dr-althea-147-barrier-cream-50ml": ProductReviews(
        "DRA005", liked=(Note("Hydrated their skin, and it looked less red."),)
    ),
    "isntree-hyaluronic-acid-aqua-gel-cream-100ml": ProductReviews(
        "ISN0010",
        liked=(Note("Gel texture that sinks in fast and leaves no greasy film."),),
        disliked=(Note("Felt light, but was not hydrating enough for them.", verified=False),),
    ),
    "iunik-black-snail-restore-cream-60ml": ProductReviews(
        "INK014", disliked=(Note("Liked the smell, but it left their skin quite oily."),)
    ),
    "iunik-beta-glucan-daily-moisture-cream-60ml": ProductReviews(
        "INK016",
        liked=(Note("Sinks in fast, is not sticky and spreads easily."),),
        disliked=(Note("Needed a lot of it, and the skin felt tight afterwards."),),
    ),
    "purito-seoul-oat-in-calming-gel-cream-100ml": ProductReviews(
        "PUR029",
        liked=(Note("Gentle and very hydrating, only a little sticky at first."),),
        disliked=(
            Note(
                "Did not hydrate their dry, sensitive skin, and the finish was sticky.",
                verified=False,
            ),
        ),
    ),
    "purito-mighty-bamboo-panthenol-cream-100ml": ProductReviews(
        "PUR064",
        liked=(Note("Feels soothing at night, also when they use strong active products."),),
        disliked=(
            Note("Rolled into small bits (pilling) under sunscreen in the morning."),
            Note("Had an itchy rash after using it.", verified=False),
        ),
    ),
    "skin1004-madagascar-centella-poremizing-light-gel-cream-75ml": ProductReviews(
        "SKI0034",
        liked=(Note("Light gel, but the skin still feels hydrated. A little goes a long way."),),
    ),
    "beauty-of-joseon-relief-sun-aqua-fresh-rice-b5-spf50-pa-50ml": ProductReviews(
        "BOJ0029", liked=(Note("Sinks in almost at once, no white cast and not too shiny."),)
    ),
    "beauty-of-joseon-relief-sun-rice-probiotics-spf50-pa-50ml": ProductReviews(
        "BOJ0013",
        liked=(Note("No white cast, feels nice and does not sting the eyes."),),
        disliked=(
            Note("Sensitive skin: got stinging, itching and red bumps on the face."),
            Note("Saw a white cast, and the skin felt dry and stung a little.", verified=False),
        ),
    ),
    "cosrx-aloe-soothing-sun-cream-spf50-pa50ml": ProductReviews(
        "CSRX014",
        liked=(Note("Light, fresh smell, hydrates without a greasy film."),),
        disliked=(
            Note("Takes a while to sink in and feels rich."),
            Note("Turned milky with sweat and rolled into small bits.", verified=False),
        ),
    ),
    "im-from-rice-sunscreen-spf-50-pa-50ml": ProductReviews(
        "IMF1019", disliked=(Note("Felt good on the skin, but left a bit of a white cast."),)
    ),
    "isntree-hyaluronic-acid-airy-sun-stick-spf50-pa-22g": ProductReviews(
        "ISN0017", liked=(Note("Goes on smoothly, not greasy, no white cast. Good for top-ups."),)
    ),
    "isntree-hyaluronic-acid-watery-sun-gel-spf50-pa-50ml": ProductReviews(
        "ISN0015",
        liked=(Note("Very light, no white cast. Used it for 2 years."),),
        disliked=(
            Note(
                "Reacted to it during the patch test, and disliked the chemical smell.",
                verified=False,
            ),
        ),
    ),
    "purito-wonder-releaf-centella-daily-sun-lotion-60ml": ProductReviews(
        "PUR056",
        liked=(Note("Light, sinks in quickly and leaves no white cast."),),
        disliked=(
            Note("Liked it, but it feels a bit heavy on the skin."),
            Note("Kept rolling into small bits, even with nothing under it.", verified=False),
        ),
    ),
    "purito-daily-soft-touch-sunscreen-spf-50-pa-60ml": ProductReviews(
        "PUR034",
        liked=(Note("Not greasy, sinks in quickly and works under makeup."),),
        disliked=(Note("Liked it, but it is thicker than they expected."),),
    ),
    "purito-daily-soft-touch-sunscreen-stick-spf50-pa-20g": ProductReviews(
        "PUR068",
        disliked=(Note("Did not like the finish: no glow and no hydration.", verified=False),),
    ),
    "round-lab-birch-juice-moisturizing-sun-cream-50ml": ProductReviews(
        "RLAB001", liked=(Note("Light, and did not irritate their skin."),)
    ),
    "skin1004-madagascar-centella-hyalu-cica-water-fit-sun-serum-spf50-pa-50ml": ProductReviews(
        "SKI006",
        liked=(Note("Sinks in fast, no white cast and no smell."),),
        disliked=(
            Note("Loved the texture, but not the shine it leaves."),
            Note("Got a few whiteheads each time they wore it.", verified=False),
        ),
    ),
    "skin1004-madagascar-centella-hyalu-cica-silky-fit-sun-stick-spf50-pa-20g": ProductReviews(
        "SKI0039-MIN",
        liked=(Note("Very easy to apply, and fits in a small bag."),),
        disliked=(Note("Good for top-ups, but worried it protects less than a liquid sunscreen."),),
    ),
    "skin1004-madagascar-centella-air-fit-suncream-light-spf30-pa-50ml": ProductReviews(
        "SKI001",
        liked=(Note("Very hydrating and no white cast."),),
        disliked=(
            Note("Disappointed by a strong bergamot oil smell and a white cast.", verified=False),
        ),
    ),
    "skin1004-madagascar-centella-air-fit-sunscreen-plus-spf-50ml": ProductReviews(
        "SKI0012",
        liked=(Note("Not greasy, and did not irritate their skin.", verified=False),),
        disliked=(Note("Good texture, but a very visible white cast.", verified=False),),
    ),
    "some-by-mi-truecica-aqua-calming-suncream-spf50-pa-50ml": ProductReviews(
        "SBM0011", liked=(Note("Light, and no white cast on their brown skin."),)
    ),
    "axis-y-dark-spot-correcting-glow-serum-50ml": ProductReviews(
        "AXI0005",
        liked=(Note("Watery, sinks in quickly and gives a light glow without breakouts."),),
        disliked=(
            Note("Decent and gentle, but did not like the smell."),
            Note("Saw no difference on marks after a month.", verified=False),
        ),
    ),
    "beauty-of-joseon-glow-deep-serum-rice-arbutin-30ml": ProductReviews(
        "BOJ0012",
        liked=(Note("Light, no perfume, and the skin feels very hydrated."),),
        disliked=(Note("Started getting irritation when using it together with the sun cream."),),
    ),
    "beauty-of-joseon-glow-serum-propolisniacinamide-30ml": ProductReviews(
        "BOJ0002",
        liked=(Note("Not too sticky or thin, and the skin feels hydrated."),),
        disliked=(
            Note("Suspects it clogged their pores: new spots after a day or two.", verified=False),
        ),
    ),
    "cosrx-the-6-peptide-skin-booster-serum-150ml": ProductReviews(
        "CSRX089", liked=(Note("On a second bottle. Leaves the skin smooth and moisturised."),)
    ),
    "purito-wonder-releaf-centella-serum-unscented-60ml": ProductReviews(
        "PUR052", liked=(Note("Not sticky and sinks in quickly. Suited their sensitive skin."),)
    ),
}
# The same product in another size.
_OTHER_SIZE = {
    "beauty-of-joseon-dynasty-cream-jumbo-100ml": "beauty-of-joseon-dynasty-cream-50g",
    "cosrx-advanced-snail-92-all-in-one-cream-50g": "cosrx-advanced-snail-92-all-in-one-cream-100g",
    "purito-seoul-oat-in-calming-gel-cream-30ml": "purito-seoul-oat-in-calming-gel-cream-100ml",
    "purito-seoul-mighty-bamboo-panthenol-cream-30ml": "purito-mighty-bamboo-panthenol-cream-100ml",
    "skin1004-madagascar-centella-hyalu-cica-water-fit-sun-serum-spf50-pa-100ml": (
        "skin1004-madagascar-centella-hyalu-cica-water-fit-sun-serum-spf50-pa-50ml"
    ),
    "skin1004-madagascar-centella-hyalu-cica-silky-fit-sun-stick-spf50-pa-7g": (
        "skin1004-madagascar-centella-hyalu-cica-silky-fit-sun-stick-spf50-pa-20g"
    ),
    "purito-wonder-releaf-centella-serum-unscented-15ml": (
        "purito-wonder-releaf-centella-serum-unscented-60ml"
    ),
}
REVIEWS = _BY_PRODUCT | {size: _BY_PRODUCT[slug] for size, slug in _OTHER_SIZE.items()}

# Our Skinnora product -> the same product and size at SkincareBD, by the title of its page in web
# search results. That shop blocks automated reading, so its price and stock are not known.
OTHER_SHOP_SLUGS = {
    "cosrx-low-ph-good-morning-gel-cleanser-150ml": "cosrx-low-ph-good-morning-gel-150ml",
    "cosrx-salicylic-acid-daily-gentle-cleanser-150ml": (
        "cosrx-salicylic-acid-daily-gentle-cleanser"
    ),
    "beauty-of-joseon-dynasty-cream-50g": "beauty-of-joseon-dynasty-cream-50ml",
    "beauty-of-joseon-relief-sun-aqua-fresh-rice-b5-spf50-pa-50ml": (
        "beauty-of-joseon-relief-sun-aqua-fresh-rice-b5-50ml"
    ),
    "beauty-of-joseon-glow-serum-propolisniacinamide-30ml": "beauty-of-joseon-glow-serum-30ml",
    "dr-althea-147-barrier-cream-50ml": "dr-althea-147-barrier-cream-50ml",
    "dr-althea-345-relief-cream-50ml": "dr-althea-345na-relief-cream-50ml",
    "isntree-hyaluronic-acid-watery-sun-gel-spf50-pa-50ml": (
        "isntree-hyaluronic-acid-watery-sun-gel-50ml"
    ),
    "isntree-hyaluronic-acid-aqua-gel-cream-100ml": "isntree-hyaluronic-acid-aqua-gel-cream-100ml",
    "isntree-hyaluronic-acid-moist-cream-100ml": "isntree-hyaluronic-acid-moist-cream-100ml",
    "skin1004-madagascar-centella-hyalu-cica-water-fit-sun-serum-spf50-pa-50ml": (
        "skin1004-madagascar-centella-hyalu-cica-water-fit-sun-serum-50ml"
    ),
    "skin1004-madagascar-centella-poremizing-deep-cleansing-foam-125ml": (
        "skin1004-madagascar-centella-poremizing-deep-cleansing-foam-125ml"
    ),
    "purito-mighty-bamboo-panthenol-cream-100ml": "purito-b5-panthenol-re-barrier-cream-80ml",
    "purito-daily-soft-touch-sunscreen-spf-50-pa-60ml": (
        "purito-seoul-purito-daily-soft-touch-sunscreen-60ml"
    ),
    "axis-y-dark-spot-correcting-glow-serum-50ml": "axis-y-dark-spot-correcting-glow-serum-50ml",
    "cosrx-advanced-snail-92-all-in-one-cream-100g": "cosrx-advanced-snail-92-all-in-one-cream",
    "cosrx-aloe-soothing-sun-cream-spf50-pa50ml": "cosrx-aloe-soothing-sun-cream-spf50-pa",
    "cosrx-the-ceramide-skin-barrier-moisturizer-80ml": (
        "cosrx-the-ceramide-skin-barrier-moisturizer-80ml"
    ),
    "cosrx-the-6-peptide-skin-booster-serum-150ml": "cosrx-the-6-peptide-skin-booster-serum-150ml",
    "anua-niacinamide-10-txa-4-serum-30ml": (
        "anua-niacinamide-10-txa-4-dark-spot-correcting-serum-30ml"
    ),
    "iunik-beta-glucan-daily-moisture-cream-60ml": "iunik-beta-glucan-daily-moisture-cream-60ml",
    "round-lab-1025-dokdo-cleanser-150ml": "round-lab-1025-dokdo-cleanser-150ml",
    "round-lab-birch-juice-moisturising-sun-stick-spf50-pa-19g": (
        "round-lab-birch-juice-moisturising-sun-stick-spf50-pa-19g"
    ),
    "round-lab-birch-juice-moisturizing-sun-cream-50ml": (
        "round-lab-eng-birch-juice-moisturizing-sun-cream-50ml"
    ),
    "cos-de-baha-azelaic-acid-10-serum-30ml-az": "cos-de-baha-azelaic-acid-10-serum-30ml",
    "tiam-vita-b3-source-serum-40ml": "tiam-vita-b3-source-40ml",
    "illiyoon-ceramide-ato-concentrate-cream-230ml": (
        "illiyoon-ceramide-ato-concentrate-cream-200ml"
    ),
}


def _slug(source_url: str) -> str | None:
    """The product part of a Skinnora address; None for samples and any other address."""
    if not is_allowed_url(source_url):
        return None
    return source_url.rstrip("/").rsplit("/", 1)[-1]


def notes_for(source_url: str) -> tuple[ShownNote, ...]:
    reviews = REVIEWS.get(_slug(source_url) or "")
    if reviews is None:
        return ()
    url = _PAGE + reviews.source
    return tuple(
        ShownNote(liked, _who(note), note.summary, url)
        for liked, notes in ((True, reviews.liked), (False, reviews.disliked))
        for note in notes
    )


def _who(note: Note) -> str:
    return "A verified buyer" if note.verified else "A buyer (not verified by the review site)"


def other_shop_url(source_url: str) -> str | None:
    slug = OTHER_SHOP_SLUGS.get(_slug(source_url) or "")
    return f"{_OTHER_SHOP}{slug}/" if slug else None
