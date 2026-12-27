"""The knowledge base: which ingredient helps with which concern, how good the evidence is, and
where that comes from (feature 28, D-35).

DRAFT, collected on 2026-12-27 from public reviews and trials; nobody with medical training has
checked it (D-32). "Helps" is about how skin looks and feels, never a cure. An ingredient without
a source we found is left out. It only orders products: exclusions use the safety lists.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import IntEnum, StrEnum

from app.domain.ingredient_lists import ACIDS, DRYING
from app.domain.safety_outcome import IngredientTag


class Need(StrEnum):
    """The seven concerns of the profile, and calming for sensitive skin."""

    BREAKOUTS = "breakouts"
    DARK_MARKS = "dark_marks"
    DRYNESS = "dryness"
    OILINESS = "oiliness"
    UNEVEN_DULL = "uneven_dull"
    FINE_LINES = "fine_lines"
    SUN_PROTECTION = "sun_protection"
    CALMING = "calming"


class Evidence(IntEnum):
    EARLY = 1  # small, uncontrolled, mixed with other ingredients, or laboratory only
    SOME = 2  # at least one controlled test on people
    GOOD = 3  # several controlled trials, or a systematic review that supports it


@dataclass(frozen=True)
class Known:
    name: str  # what the user reads
    label: re.Pattern[str]  # finds it in a normalised label name
    helps: Mapping[Need, Evidence]
    source: str
    other_sources: Mapping[Need, str] = field(default_factory=dict)  # where another page says it
    title: re.Pattern[str] | None = None  # other words for it in a product name
    tiny: bool = False  # works at very small amounts, so its place in the list says little
    in_wash: bool = False  # was tested in a product that is washed off
    sunscreen_only: bool = False
    once: bool = False  # one product with it is enough in a routine (careful default, no source)


_PMC = "https://pmc.ncbi.nlm.nih.gov/articles/"
_PUBMED = "https://pubmed.ncbi.nlm.nih.gov/"
_AAD = "https://www.aad.org/public/"
GOOD, SOME, EARLY = Evidence.GOOD, Evidence.SOME, Evidence.EARLY
_N = Need


def _k(
    name: str,
    label: str,
    helps: Mapping[Need, Evidence],
    source: str,
    title: str = "",
    also: Mapping[Need, str] | None = None,
    **options: bool,
) -> Known:
    words = re.compile(title) if title else None
    return Known(name, re.compile(label), helps, source, also or {}, words, **options)


KNOWLEDGE: tuple[Known, ...] = (
    _k(
        "Niacinamide",
        r"\bniacinamide\b",
        {
            _N.DARK_MARKS: GOOD,
            _N.OILINESS: SOME,
            _N.BREAKOUTS: SOME,
            _N.UNEVEN_DULL: SOME,
            _N.FINE_LINES: SOME,
            _N.DRYNESS: SOME,
        },
        _PMC + "PMC11047333/",
    ),
    _k(
        "Azelaic acid",
        r"\bazelaic acid\b",
        {_N.DARK_MARKS: GOOD, _N.BREAKOUTS: SOME},
        _PMC + "PMC10718129/",
        also={_N.BREAKOUTS: _PMC + "PMC7193765/"},
        once=True,
    ),
    _k("Kojic acid", r"\bkojic acid\b", {_N.DARK_MARKS: GOOD}, _PMC + "PMC10718129/", once=True),
    _k(
        "Tranexamic acid",
        r"\btranexamic acid\b",
        {_N.DARK_MARKS: SOME},
        _PMC + "PMC9805721/",
    ),
    _k(
        "Arbutin",
        r"\barbutin\b",
        {_N.DARK_MARKS: SOME, _N.UNEVEN_DULL: EARLY},
        _PMC + "PMC10718129/",
    ),
    _k(
        "Vitamin C",
        r"(?<!ethyl )\bascorbic acid\b",
        {
            _N.UNEVEN_DULL: GOOD,
            _N.DARK_MARKS: SOME,
            _N.FINE_LINES: SOME,
            _N.SUN_PROTECTION: EARLY,
        },
        _PUBMED + "37128827/",
        r"\bvitamin c\b|\bvita c\b",
        also={_N.SUN_PROTECTION: _PMC + "PMC6415704/"},
        once=True,
    ),
    _k(
        "Vitamin C derivative",
        r"ethyl ascorbic acid|ascorbyl glucoside|ascorbyl phosphate|ascorbyl tetraisopalmitate"
        r"|tetrahexyldecyl ascorbate",
        {_N.UNEVEN_DULL: SOME, _N.DARK_MARKS: SOME, _N.FINE_LINES: EARLY},
        _PMC + "PMC13588479/",
        r"\bvitamin c\b|\bvita c\b",
        once=True,
    ),
    _k(
        "Licorice",
        r"glycyrrhiza (glabra|uralensis|inflata)|\bglabridin\b",
        {_N.DARK_MARKS: EARLY},
        _PMC + "PMC8230945/",
        r"\blicorice\b",
    ),
    _k(
        "Galactomyces ferment",
        r"\bgalactomyces\b",
        {_N.DARK_MARKS: EARLY, _N.FINE_LINES: EARLY},
        _PUBMED + "33938432/",
    ),
    _k(
        "Salicylic acid (BHA)",
        r"(?<!capryloyl )\bsalicylic acid\b|\bbetaine salicylate\b|\bsodium salicylate\b",
        {_N.BREAKOUTS: SOME},
        _PMC + "PMC3080563/",
        r"\bbha\b",
        in_wash=True,
        once=True,
    ),
    _k(
        "Benzoyl peroxide",
        r"\bbenzoyl peroxide\b",
        {_N.BREAKOUTS: GOOD},
        _PMC + "PMC7077870/",
        in_wash=True,
        once=True,
    ),
    _k(
        "Tea tree oil",
        r"(tea tree|melaleuca alternifolia).*\boil\b",
        {_N.BREAKOUTS: SOME},
        _PUBMED + "17314442/",
        r"\btea tree\b",
    ),
    _k(
        "Green tea",
        r"\bcamellia sinensis\b|\bgreen tea\b|\bepigallocatechin gallate\b",
        {_N.OILINESS: SOME, _N.BREAKOUTS: SOME},
        _PMC + "PMC5384166/",
    ),
    _k("Propolis", r"\bpropolis\b", {_N.BREAKOUTS: EARLY}, _PMC + "PMC6298394/"),
    _k(
        "Snail mucin",
        r"\bsnail (secretion filtrate|mucin)\b",
        {_N.BREAKOUTS: EARLY},
        _PMC + "PMC12608720/",
    ),
    _k(
        "Glycolic acid (AHA)",
        r"^glycolic acid$",
        {_N.UNEVEN_DULL: GOOD, _N.FINE_LINES: SOME},
        _PMC + "PMC12289910/",
        r"\baha\b",
        once=True,
    ),
    _k(
        "Lactic acid (AHA)",
        r"^lactic acid$",
        {_N.UNEVEN_DULL: SOME, _N.FINE_LINES: SOME},
        _PMC + "PMC3047947/",
        r"\baha\b",
        once=True,
    ),
    _k(
        "Retinol",
        r"^retinol$",
        {_N.FINE_LINES: GOOD, _N.UNEVEN_DULL: SOME},
        _PMC + "PMC12289910/",
        r"\bretinol\b",
        tiny=True,
        once=True,
    ),
    _k(
        "Retinal",
        r"^(retinal|retinaldehyde)$",
        {_N.FINE_LINES: SOME, _N.UNEVEN_DULL: SOME},
        _PMC + "PMC9618501/",
        r"\bretinal(dehyde)?\b",
        tiny=True,
        once=True,
    ),
    _k(
        "Bakuchiol",
        r"\bbakuchiol\b",
        {_N.FINE_LINES: SOME, _N.DARK_MARKS: EARLY},
        _PUBMED + "29947134/",
        tiny=True,
        once=True,
    ),
    _k(
        "Adenosine",
        r"^adenosine$",
        {_N.FINE_LINES: SOME},
        _PUBMED + "18489289/",
        tiny=True,
    ),
    _k(
        "Peptides",
        r"\bpalmitoyl pentapeptide|\bacetyl hexapeptide|\bpalmitoyl hexapeptide",
        {_N.FINE_LINES: SOME},
        _PMC + "PMC10005804/",
        r"\bpeptides?\b",
        tiny=True,
    ),
    _k(
        "Copper peptide",
        r"\bcopper tripeptide",
        {_N.FINE_LINES: EARLY},
        _PMC + "PMC11830136/",
        tiny=True,
    ),
    _k(
        "Glycerin",
        r"^(glycerin|glycerol)$",
        {_N.DRYNESS: GOOD},
        _PMC + "PMC4025519/",
        in_wash=True,
    ),
    _k("Urea", r"^urea$", {_N.DRYNESS: GOOD}, _PUBMED + "14572299/"),
    _k(
        "Ceramides",
        r"\bceramide\b",
        {_N.DRYNESS: SOME},
        _PMC + "PMC6197824/",
        tiny=True,
    ),
    _k(
        "Hyaluronic acid",
        r"hyaluron",
        {_N.DRYNESS: SOME},
        _PMC + "PMC4025519/",
        tiny=True,
    ),
    _k(
        "Colloidal oatmeal",
        r"\bavena sativa\b|\bcolloidal oatmeal\b",
        {_N.DRYNESS: SOME, _N.CALMING: SOME},
        _PUBMED + "27272074/",
    ),
    _k(
        "Centella",
        r"\bcentella\b|\bmadecassoside\b|\basiaticoside\b|\bmadecassic acid\b|\basiatic acid\b",
        {_N.CALMING: SOME, _N.DRYNESS: EARLY},
        _PMC + "PMC4852572/",
        r"\bcica\b",
    ),
    _k(
        "Panthenol (vitamin B5)",
        r"\bpanthenol\b",
        {_N.CALMING: EARLY, _N.DRYNESS: EARLY},
        _PMC + "PMC9796422/",
        in_wash=True,
    ),
    _k(
        "UV filters",
        r"\bzinc oxide\b|\btitanium dioxide\b|\btriazone\b|\bmethoxyphenyl triazine\b"
        r"|\bhydroxybenzoyl hexyl benzoate\b|\bmethoxycinnamate\b|\bhomosalate\b|\boctocrylene\b"
        r"|\bethylhexyl salicylate\b|\btetramethylbutylphenol\b|\bpolysilicone-15\b"
        r"|\bterephthalylidene dicamphor\b|\bbutyl methoxydibenzoylmethane\b"
        r"|\bdrometrizole trisiloxane\b",
        {_N.SUN_PROTECTION: GOOD, _N.DARK_MARKS: SOME},
        "https://www.fda.gov/drugs/understanding-over-counter-medicines/"
        "questions-and-answers-fdas-regulatory-actions-over-counter-sunscreen",
        also={_N.DARK_MARKS: _AAD + "everyday-care/skin-care-secrets/routine/fade-dark-spots"},
        tiny=True,
        sunscreen_only=True,
    ),
)


class Skin(StrEnum):
    SENSITIVE = "sensitive"
    DRY = "dry"
    BREAKS_OUT = "breaks_out"


@dataclass(frozen=True)
class LessSuited:
    skin: Skin
    note: str
    source: str
    tags: frozenset[IngredientTag] = frozenset()
    label: re.Pattern[str] | None = None


_T = IngredientTag
LESS_SUITED: tuple[LessSuited, ...] = (
    LessSuited(
        Skin.SENSITIVE,
        "It has fragrance, a common cause of skin allergy. You said your skin is sensitive.",
        "https://www.nhs.uk/conditions/contact-dermatitis/",
        frozenset({_T.FRAGRANCE}),
    ),
    LessSuited(
        Skin.SENSITIVE,
        "It has a strong active that can sting. You said your skin is sensitive.",
        _AAD + "everyday-care/skin-care-secrets/anti-aging/retinoid-retinol",
        ACIDS | {_T.RETINOID, _T.BENZOYL_PEROXIDE},
    ),
    LessSuited(
        Skin.DRY,
        "It has a drying ingredient, and your skin is dry or dehydrated.",
        _AAD + "diseases/eczema/types/atopic-dermatitis/atopic-dermatitis-coping",
        DRYING,
        re.compile(r"^(alcohol|alcohol denat|sd alcohol.*|ethanol)$"),
    ),
    LessSuited(
        Skin.BREAKS_OUT,
        "It has a rich oil or butter, and your skin breaks out easily.",
        _AAD + "diseases/acne/skin-care/tips",
        label=re.compile(
            r"cocos nucifera.*\boil\b|\bcoconut oil\b|\bshea\b.*\bbutter\b|\bbutyrospermum parkii\b"
            r"|\bcocoa\b.*\bbutter\b|\bmineral oil\b|\bparaffinum liquidum\b|\bpetrolatum\b"
            r"|\blanolin\b"
        ),
    ),
)

# Names that are normally at most about 1% of a product: what follows them is less still.
ONE_PERCENT = re.compile(
    r"^(phenoxyethanol|ethylhexylglycerin|xanthan gum|carbomer|disodium edta|tocopherol)$"
)
