"""What fixed code decides around the agent (feature 26): where a message goes before any AI sees
it, and whether the agent's answer may be shown. DRAFT word lists, like the reaction keywords.
"""

import json
import re
import unicodedata
from collections.abc import Collection, Sequence
from enum import StrEnum
from typing import Any

from app.domain.ai_checks import has_link
from app.domain.korean_brands import brand_in_name
from app.domain.warning_words import keyword_signs, plain_words

MAX_ANSWER = 600
MAX_SHOWN = 3


class Route(StrEnum):
    WARNING_SIGN = "warning_sign"  # the safety question
    REACTION = "reaction"  # the "Having a reaction?" page
    HEALTH = "health"  # the safety check: health details are never sent to the AI (D-05)
    ALLERGY = "allergy"  # the avoid list in the profile: not sent to the AI either
    AGENT = "agent"


_REACTION = re.compile(
    r"\b(rash(es)?|hives|itch\w*|sting(s|ing)?|stung|burn(s|ed|ing|t)?|irritated|reaction)\b"
)
_GAP = r"(?:[^ .]+ ){0,3}"
_HEALTH = re.compile(
    unicodedata.normalize(
        "NFC",
        r"pregn|breast ?feed"
        r"|\b(have|having|expecting|trying for) (a|our|my|another)( first)? baby\b"
        r"(?! (sun|cream|lotion|cleanser|soap|oil|skin|product|shampoo))"
        r"|\bdue date\b|trimester|\bnursing\b|\blactating\b|\bconceiv|\bivf\b"
        r"|\bcarrying (?:a|our|my) baby\b|\bbaby on the way\b"
        r"|\bgave birth\b|\bbirth control\b|\bcontracepti"
        r"|\bperiod is late\b|\bmissed (?:my|a) period\b|\bmiscarr"
        r"|\bexpecting (?:in|soon|twins)\b|\b(?:weeks?|months?) along\b"
        r"|isotretinoin|accutane|tretinoin|adapalene"
        r"|eczema|rosacea|psoriasis|dermatitis|melasma|prescri|steroid|\blaser\b|chemical peel"
        rf"|\bmicroneedl|\b(?:had|got|did) {_GAP}peel\b(?! off)"
        r"|\bmy (?:skin )?(?:doctor|dermatologist)\b|\bsurgery\b|\blupus\b"
        r"|\bdiabet|\bblood (?:thinner|pressure|sugar)|\bhigh sugar\b|\bbp\b|thyroid"
        r"|\basthma|\bcancer\b|\bchemo|\bhepatitis|\barthritis|\bvitiligo|\bbotox\b|\bstitches\b"
        r"|\bepilep|\b(?:heart|kidneys?|liver) (?:are bad|is bad|disease|condition|problem|patient)"
        r"|\bpcos\b"
        r"|\bantibiotic|\binsulin\b|\bwarfarin\b"
        rf"|\b(?:take|taking|on) {_GAP}(?:medicines?|medications?|pills|tablets)\b"
        # Bangla in English letters
        r"|\bg[ao]rb?[vb]h?o|\bbacc?h?c?ha (?:hobe|hoibe|nite|nib|neo)|\bbuker dudh"
        r"|\bpete? (?:e )?bacc?h?c?ha"
        r"|\bda[ck]+tar\b|\b(?:sugar|pressure) (?:ache|high|besi|beshi)\b|\bhigh pressure\b"
        r"|\bd[ai]+a?b[ei]t|\brokto patla|\bhapani"
        rf"|\bo?u?(?:sh?|s)udh {_GAP}(?:kha[iy]?|khac\w*|nei|nicc?h\w*|chol\w*)\b"
        # Bangla
        r"|গর্ভ|প্রেগন|অন্তঃসত্ত|(?:বাচ্চা|সন্তান) (?:হবে|নিতে|নেও|নিব|নিচ্ছি)|বুকের দুধ|মা হতে"
        r"|(?:কিডনি|হার্ট|লিভার)[^ .]* (?:রোগ|সমস্যা)"
        r"|ডায়াবে|থাইরয়েড|ইনসুলিন|রক্ত পাতলা|রক্তচাপ|প্রেশার|হাঁপানি|একজিমা|সোরিয়াসিস"
        rf"|(?:আমার|আমাকে) ডাক্তার|ডাক্তার[^ .]* {_GAP}(?:দিয়ে|দিছ|দেয়|বলে)"
        rf"|(?:ওষুধ|ঔষধ) {_GAP}(?:খাই|খাচ্ছি|নিই|নিচ্ছি|চলছে)",
    )
)


# Someone's own allergy. "Allergens" or "hypoallergenic" in a question about a product is not.
_ALLERGY = re.compile(
    unicodedata.normalize("NFC", r"\ballerg(y|ies|ic)\b|\belarji\b|\ba?larji\b|অ্যালার্জি|এলার্জি")
)


# A question about a product, or "does not sting", is not a reaction.
_NOT_A_REACTION = re.compile(
    r"(?<!why )\b(?:does|do|will|would|can|could) (?:(?!my |i |me )[^ .]+ ){1,5}"
    r"(?:sting|burn|itch|irritate)\b"
    r"|\b(?:does not|doesn't|don't|do not|won't|will not|never|without|non) "
    r"(?:sting|burn|itch)(?:s|ing)?\b"
    r"|\banti itch\b|\bburnt (?:orange|red|brown)\b"
)
# "I don't have any reaction" and "can retinol cause a rash?" (feature 30). Only these words are
# taken out: any other sign in the message still counts, and so does "no reaction until today".
_SIGN = r"(?:rash(?:es)?|hives|itch(?:y|ing)|stinging|burning|reaction)"
_DENIED = re.compile(
    r"\b(?:no|not|without|do not|don't|dont|didn't|didnt|haven't|havent|isn't|isnt) "
    r"(?:(?:have|having|had|got|get|getting|see|seeing|any|a|an|my|skin|allergic|kind|sort|of) )"
    rf"{{0,4}}{_SIGN}(?: (?:or|and|nor) (?:any |a )?{_SIGN})*\b"
    r"(?! (?:until|till|before|at first|yesterday|like|this|that|so|as|now|any ?more)\b)"
    r"|(?<!why )\b(?:does|do|will|would|can|could|may|might) "
    r"(?:(?!my |i |me |this |these )[^ .]+ ){1,4}(?:cause|give|trigger) "
    rf"(?:(?:a|an|any|you|people|skin|allergic) ){{0,3}}{_SIGN}\b"
    r"(?! (?:on|over|all|like|this|that|i|in|after)\b)"
)


def route(message: str) -> Route:
    text = plain_words(message)
    if keyword_signs(message):
        return Route.WARNING_SIGN
    if _REACTION.search(_DENIED.sub(" . ", _NOT_A_REACTION.sub(" . ", text))):
        return Route.REACTION
    if _HEALTH.search(text):
        return Route.HEALTH
    if _ALLERGY.search(text):
        return Route.ALLERGY
    return Route.AGENT


_MEDICAL = re.compile(
    r"\bcur(e|es|ed|ing)\b|diagnos|\bheal(s|ed|ing)?\b|\btreats?\b|guarantee|prescri|pregnan"
    r"|breast ?feed|medically|clinically"
    r"|\b(doctor|dermatologist)s?[ -](approved|recommended|tested)"
    r"|(completely|totally|perfectly|100%) safe|\bsafe (for|to|with|during)\b",
    re.IGNORECASE,
)


# Instructions come from how_to_use, which code writes from our own rules.
_USAGE = re.compile(
    r"\b(once|twice|thrice|(one|two|three|\d+)([- ](to )?\d+)? times) (a |per |every )?"
    r"(day|daily|week|weekly|night|month)\b"
    r"|\bevery (other |second |third |single )?(day|night|morning|evening)\b"
    r"|\b(use|apply|put|wear)\b.*\b(daily|nightly|before|after|first|last|at night"
    r"|(in the|each) (morning|evening))\b",
    re.IGNORECASE,
)


# The same said with "add", "layer" or "try". "Add a sunscreen first" is not one: it is what to buy.
_STEP = (
    r"(cleans\w+|moisturi[sz]\w+|serum|toner|sunscreen|retin\w+|treatment|cream|washing|shower|bed)"
)
_TIP = re.compile(
    r"\b(add(ed|ing)?|layer(ed|ing)?|appl(y|ied|ying)|put|goes|try|start|(be|is|are|best) used)\b"
    rf"(\W+\w+){{0,6}}?\W+(after|before)\W+((your|the|a|any|each)\W+)?{_STEP}\b"
    r"|\b(add|layer|try|start)\b.*\b(daily|nightly|at night|(in the|each) (morning|evening))\b",
    re.IGNORECASE,
)


# What the AI likes to add although no shop or buyer said it (step 3 of feature 26).
_CLAIMS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"white[- ]?cast",
        r"\bmatt(e|ify\w*)\b|\bshin(e|y)\b",
        r"\blight[- ]?weight\b|\blight (texture|feel|formula|cream|gel|lotion)\b",
        r"\b(non-?)?greasy\b|\bstick(y|iness)\b",
        r"\babsorb\w*|\bsinks? in\b",
        r"\b(fragrance|scent|perfume)[- ]free\b|\bunscented\b"
        r"|\b(no|without) (added )?(fragrance|perfume)\b",
        r"\bsmells?\b|\bscent(ed)?\b(?![- ]free)",
        r"\b(oil|alcohol|paraben|sul(ph|f)ate|silicone)s?[- ]free\b",
        r"comedogenic|hypoallergenic|\bvegan\b|cruelty[- ]free",
        r"\btextures?\b|\bfinish\b",
        r"\bgentl[ey]\b|\bmild(ly)?\b|\bstrip(s|ped|ping)?\b",
        r"\b(formulated|designed|developed|created|tailored|made|specially|specifically) "
        r"(\w+ )?for\b",
        r"\bpopular\b|\bbest[- ]?sell\w*|\bfavou?rite\b|\bhighly rated\b",
    )
)
_NOT_KNOWN = re.compile(
    r"\bno (information|data|details)\b|\bfound (no|none|nothing)\b"
    r"|(\bnot|n't|\bcannot) (know|say|tell|confirm|check|find)\b",
    re.IGNORECASE,
)


def _plain_signs(text: str) -> str:
    """The AI writes special hyphens and apostrophes that a word list would miss."""
    return re.sub(r"[\u2010-\u2015]", "-", text).replace("\u2019", "'")


def invented_claim(sentence: str, facts: str) -> str | None:
    """A property the sentence gives a product that is nowhere in that product's own data."""
    sentence, facts = _plain_signs(sentence), _plain_signs(facts)
    if _NOT_KNOWN.search(sentence):
        return None
    for claim in _CLAIMS:
        if (found := claim.search(sentence)) and not claim.search(facts):
            return found.group()
    return None


_MARKS = re.compile(r"[*`]+|#+(?!\d)")
_CARD_LIST = re.compile(
    r"\s*\b(?:cards?|product[_ ]numbers?): *(?:\[[\d, ]*\]|\d[\d, and]*)\.?", re.IGNORECASE
)
_SHOWN_LIST = re.compile(r"\s*\bShown: .*$", re.DOTALL)  # only chat_memory.py writes this
_CARD_NUMBER = re.compile(r"(, | ?\()product #?\d+(?=\))", re.IGNORECASE)
_PRODUCT_NUMBER = re.compile(r"\bproduct (#|no\.? ?|number )?\d+\b(?! ?(ml|g)\b)", re.IGNORECASE)


_CODE = re.compile(r'\{\s*"')
_BEFORE_CODE = re.compile(r"(?:`{3}\s*)?(?:\bjson\b)?\s*(?:(?:functions\.)?give_answer\s*\(?)?\s*$")
_AFTER_CODE = re.compile(r"^\s*\)?\s*(?:`{3})?")


def split_code(text: str) -> tuple[str, dict[str, Any] | None]:
    """The words, and the first JSON object the AI wrote between them. What cannot be read as
    JSON was cut off, so the rest of the text goes with it."""
    first: dict[str, Any] | None = None
    while start := _CODE.search(text):
        try:
            data, end = json.JSONDecoder().raw_decode(text, start.start())
        except ValueError:
            data, end = {}, len(text)
        first = data if first is None else first
        before = _BEFORE_CODE.sub("", text[: start.start()])
        text = f"{before} {_AFTER_CODE.sub('', text[end:])}"
    return text.strip(), first


def plain_text(text: str) -> str:
    """The answer without markdown, raw code and the numbers only the AI knows."""
    text, _ = split_code(text)
    text = _SHOWN_LIST.sub("", text)
    text = _CARD_LIST.sub("", _MARKS.sub("", text))
    text = _CARD_NUMBER.sub(lambda m: "" if m[1] == ", " else " (", text).replace(" ()", "")
    return " ".join(text.split())


def _brands(text: str) -> set[str]:
    words = text.split()
    found = (brand_in_name(" ".join(words[start:])) for start in range(len(words)))
    return {brand for brand in found if brand}


_PRICE = re.compile(
    r"(?:\b(?:bdt|tk|taka)\b\.?|৳)\s*(\d[\d,]*)|(\d[\d,]*)\s*(?:(?:bdt|tk|taka)\b|৳)", re.IGNORECASE
)
_THOUSANDS = re.compile(r"(\d+(?:\.\d+)?) ?(?:k\b|thousand|ha[jz]ar|হাজার)", re.IGNORECASE)


def prices_in(text: str) -> set[int]:
    return {int((a or b).replace(",", "")) for a, b in _PRICE.findall(text)}


def _known_prices(known_text: str) -> set[int]:
    """Every number the agent was given, and what two of the prices cost together."""
    given = {int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", known_text)}
    given |= {round(float(n) * 1000) for n in _THOUSANDS.findall(known_text)}
    prices = {int(n) for n in re.findall(r'"price_bdt": (\d+)', known_text)}
    prices |= prices_in(known_text)
    return given | {a + b for a in prices for b in prices}


def answer_problem(
    text: str, wanted: Sequence[int], offered: Collection[int], known_text: str
) -> str | None:
    """Why the answer may not be shown, in words the agent can act on. None means it may.

    `known_text` is everything the agent was given: it may only name brands it has seen there."""
    if not text.strip():
        return "The text is empty."
    if len(text) > MAX_ANSWER:
        return f"The text is too long. Use at most {MAX_ANSWER} characters."
    if has_link(text):
        return "Do not write a link."
    if _MEDICAL.search(text):
        return "Do not make a medical or safety claim. Describe the product only."
    if any(_USAGE.search(part) or _TIP.search(part) for part in re.split(r"[.!?;\n]", text)):
        return "Do not write how, when or how often to use a product. Call how_to_use instead."
    if _PRODUCT_NUMBER.search(text):
        return "Do not write product numbers in the text. The user cannot see them: use names."
    if (
        len(wanted) > MAX_SHOWN
        or len(set(wanted)) != len(wanted)
        or not set(wanted) <= set(offered)
    ):
        return f"Use at most {MAX_SHOWN} different product numbers that the tools gave you."
    if _brands(text) - _brands(known_text):
        return "You named a brand that no tool gave you."
    if made_up := prices_in(text) - _known_prices(known_text):
        return (
            f"No tool and not the user gave the price {min(made_up)}. Leave it out. Never name the "
            "limit you searched with."
        )
    return None


_SUITS = re.compile(
    r"\b(suits?|suitable|good|fine|right|okay|ok|perfect|best)( for| to use for)? (you|your)\b",
    re.IGNORECASE,
)


def general_problem(text: str) -> str | None:
    """A general answer has no tool behind it, so it may say less: also no brand at all."""
    if _SUITS.search(text):
        return "Do not say whether something suits the user. Call check_ingredient for that."
    return answer_problem(text, (), (), "")
