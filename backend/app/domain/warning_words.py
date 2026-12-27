"""The keyword check on a typed message (slice 6c): which warning signs may it mention? It needs no
AI, so it also works when the AI is down. English, and Bangla in both alphabets.

A hit only asks the yes/no safety question and can never clear a sign, so "no swelling" still
asks, and a word too many is better than one too few. DRAFT list: nobody medical has checked it.
"""

import re
import unicodedata

from app.domain.reaction_rules import PRODUCT_REACTION
from app.domain.safety_rules import WarningSign

_GAP = r"(?:[^ .]+ ){0,3}"  # up to three words in between, in the same sentence
_NOT = r"(?:can't|cant|cannot|can not|couldn't|could not|unable to|hard to|struggling to)"
_GOT = r"(?:is|are|got|gotten|getting|became|become|becoming|went|turned|grew|blew)"

# Product words that only look like a sign. They are taken out before the check, unless the words
# just before say that it happened ("my skin is peeling cream made it worse").
_HAPPENED = r"(?<!\bis )(?<!\bare )(?<!\bskin )(?<!\bface )(?<!\bstarted )(?<!\bkeeps )"
_HARMLESS = re.compile(
    rf"{_HAPPENED}\bpeeling (?:gel|pads?|solution|serum|cream|mask|toner|ampoule|product)s?\b"
    r"|\bspreadab\w+|\b(?:good for|easy to|easier to) spread(?:ing)?\b"
    r"|\bspread(?:s|ing)? (?:easily|evenly|smoothly|nicely)\b"
    r"|\ball over body (?:use|sunscreen|cream|lotion|wash)\b"
    r"|\b(?:use|apply|wear) (?:it |this )?all over\b"
    r"|\bbreathab\w+|\b(?:lets?|allows?) (?:my |the )?skin (?:to )?breathe\b"
    r"|\bconfused (?:about )?(?:which|between)\b"
    r"|\bfaint(?:ly)? (?:smell|scent|fragrance|perfume)\w*|\btongue twister\w*|\bblister packs?\b"
)

_FACE = r"(?:face|lips?|mouth|tongue|throat|eyes?|eyelids?|cheeks?|jaw|neck)"
_BIG = r"(?:so |very |really |too |much |twice )*(?:big|bigger|huge|fat|fatter|thick|thicker|puffy)"
_TIGHT = r"(?:tight\w*|clos(?:ing|es|ed up)|shut\w*|narrow\w*|block(?:ed|ing)|constrict\w*)"
_SPOTS = r"(?:rash\w*|hives|spots|bumps|dots|patches|redness)"
_EVERYWHERE = r"(?:everywhere|(?:whole|entire|full) body)"

# Bangla in English letters has no fixed spelling, so these allow the common ones.
_MUKH = (
    r"(?:mu?o?kh?(?:e|er|ta)?|face|lips?|th?h?on?t(?:h|e|ta)?|gola|gala|ji(?:bh|v|b)h?a?"
    r"|cho?kh?h?(?:e|er)?)"
)
_CHOKH = r"\b(?:ch?okh|chok|cokh)(?:e|er|ta)?\b"
_SHASH = r"\b(?:ni\w?)?(?:sh|s)h?(?:w|v|b)?ash?\b"

_SIGNS: dict[str, tuple[str, ...]] = {
    WarningSign.FACE_SWELLING.value: (
        r"\bswel\w*|\bswol\w*",
        rf"\b{_FACE} {_GAP}(?:puffed|puffing|balloon\w*|blown up|{_GOT} {_BIG})\b",
        rf"\b{_FACE} {_GAP}(?:twice|double) (?:its|the|their|in size)\b",
        rf"\b(?:stuck|lump) {_GAP}throat\b",
        rf"\bgola {_GAP}bond\w*|গলা[^ .]* {_GAP}বন্ধ",
        rf"\b(?:puffed|puffing|puffy|puffiness) {_GAP}(?:face|lips?|mouth|tongue|throat)\b",
        rf"\btongue\b|\b(?:throat|neck) {_GAP}{_TIGHT}|\b{_TIGHT} {_GAP}throat\b",
        rf"\bfeels? {_GAP}thick\b|\bswallow(?:ing)?\b",
        rf"\b(?:lips?|th?h?on?t|jib\w*) {_GAP}mota\b|(?:ঠোঁট|ঠোট|জিভ)[^ .]* {_GAP}মোটা",
        rf"\b{_MUKH} {_GAP}(?:ph|f)[uo]l(?:e|a|o|i|ch|s|t)\w*",
        rf"(?:মুখ|ঠোঁট|ঠোট|গলা|জিহ্বা|জিভ|চোখ|গাল)[^ .]* {_GAP}(?:ফুলে(?!র)|ফুলছ|ফোলা)",
    ),
    WarningSign.BREATHING.value: (
        r"\bbreat?h|wheez|\bchok(?:ing|ed)\b|\bgasp|\bsuffocat|\banaphyla",
        rf"\b{_NOT} {_GAP}air\b|\b(?:for|enough|no|need) air\b(?! con)",
        rf"\b{_NOT} (?:talk|speak)\b(?! to)|\bkotha bolte {_GAP}(?:kos|par)\w*",
        rf"কথা বলতে {_GAP}(?:কষ্ট|পারছি না)",
        rf"\bbuke? {_GAP}(?:chap|b[ay]*tha|betha|dho?r)\w*|বুক[^ .]* {_GAP}(?:চাপ|ব্যথা|ধড়ফড়)",
        rf"\bchest {_GAP}(?:{_TIGHT}|pain\w*|hurt\w*)|\b(?:tight\w*|pain) {_GAP}chest\b",
        r"\b(?:blue|bluish|gr[ea]y|pale) lips?\b",
        rf"\blips? {_GAP}(?:blue|bluish|gr[ea]y)\b|\blips? {_GOT} {_GAP}(?:purple|pale|white)\b",
        rf"{_SHASH} {_GAP}(?:nit|nee?t|kos|bond|at[ko]|tan|par|nai)\w*",
        r"\bdom (?:bon|at[ko]|nit)\w*",
        r"(?<!বি)শ্বাস|দম (?:বন্ধ|আটক|নিত)",
    ),
    WarningSign.EYE_INJURY.value: (
        r"\b(?:in|into|inside) (?:my|the|his|her|both|one|an)(?: left| right)? eyes?\b"
        r"(?! (?:area|cream|contour|serum|zone))",
        rf"\beyes? {_GAP}(?:burn|hurt|pain|sting|sore|ach(?:e|ing))\w*",
        rf"\b{_NOT} see(?: (?:clearly|properly|well|out)\b| \.|$)",
        rf"\b(?:vision|sight|eyes?|everything) {_GAP}blur\w*|\bblur\w* (?:vision|sight|eyes?)\b",
        rf"\b(?:seeing|see) double\b|\b(?:vision|sight|eyes?|everything) {_GAP}foggy\b",
        rf"\beyes? {_GOT} {_GAP}(?:red|water\w*)\b|\b{_NOT} open {_GAP}eyes?\b",
        r"\beyes? won't open\b",
        rf"\b(?:lost|losing) {_GAP}(?:vision|sight)\b|\b(?:going|went) blind\b",
        rf"{_CHOKH} {_GAP}(?:jol|jal|jh?aps|betha|b[ay]a?tha|dhuk|khulte|lal)\w*",
        rf"{_CHOKH} {_GAP}(?:gese|gece|geche|lege|pore(?!s))\w*",
        r"\bdekhte (?:par|pac)\w* na\b|দেখতে (?:পাচ্ছি|পারছি|পাই) না",
        rf"চোখ[^ .]* {_GAP}(?:ঢুক|জ্বল|জ্বাল|ব্যথা|ব্যাথা|ঝাপসা|লেগে|পড়ে|খুলতে|লাল)",
    ),
    WarningSign.FAINT_WITH_SWELLING.value: (
        r"\bfaint|\bdizz|\blight ?headed|\bconfused\b|\bpass(?:ed|ing)? out\b",
        r"\bcollaps(?:ed|ing)\b|\b(?:nearly|almost) (?:fell|fall|collapse)",
        r"\b(?:i|and) fell\b(?! in love| for)|\bfell down\b",
        rf"\bblack(?:ed|ing) out\b|\bwent black\b|\bheart {_GAP}(?:rac|pound)ing\b|\bpalpitat",
        r"\b(?:room|head) is spinning\b|\bunconscious\b",
        r"\bmatha\w* (?:ta )?ghur|\b(?:og|ag)(?:g|y)?an\b|\bbehu[sh]+\b",
        r"মাথা[^ .]* ঘু|অজ্ঞান|বেহুঁশ|বেহুশ",
    ),
    WarningSign.BLISTERING_RASH.value: (
        rf"\bblister|\bpeeling\b|\bskin {_GAP}(?:peeled|peels|coming off|falling off)",
        r"\bfilled with (?:water|fluid|liquid)\b",
        r"\bmouth sores?\b|\beye sores?\b|\bsores? in my (?:mouth|eyes?)\b",
        r"\b(?:ph|f)osh?[ck]+a|\bcham[dr]+a uth",
        r"ফোসকা|ফোস্কা|চামড়া উঠ",
    ),
    WarningSign.NON_FADING_RASH.value: (
        r"\b(?:does not|doesn't) fade|\bglass test|\bpurple spots",
    ),
    WarningSign.HOT_SWOLLEN_WITH_FEVER.value: (
        r"\bhigh temperature|\bshiver|\bchills\b",
        rf"\bfeel(?:ing|s)? {_GAP}(?:ill|unwell|sick)\b(?! of)",
    ),
    WarningSign.PAINFUL_SWELLING_OR_FEVER.value: (
        r"\bpus\b|\bfever(?:ish)?\b|\b(?:golden|yellow) crust|\bhot and painful|\binfect(?:ed|ion)",
        r"\bj[wv]?or (?:as|es|ho|ach|uth)\w*|\bga(?:ye|e|y) j[wv]?or\b",
        r"\b(?:yellow|green) (?:liquid|fluid)\b|জ্বর|পুঁজ",
    ),
    WarningSign.FAST_SPREADING_RASH.value: (
        r"\bspread|\ball over\b",
        rf"\b{_SPOTS} {_GAP}(?:bigger|larger|worse|grow(?:s|ing)|grew|{_EVERYWHERE})\b",
        rf"\b(?:rash|redness) {_GAP}(?:went from|mov(?:ed|ing)|reach\w*|climb\w*)",
        rf"\bgrowing rash\b|\b{_EVERYWHERE} {_GAP}{_SPOTS}",
        r"\bch?h?or(?:iy|ay|ie|ac)\w*",
        rf"\b(?:sara|puro|pura) (?:ga|sho?ri?r|so?ri?r)\w* {_GAP}(?:lal|dana|rash|chulk)\w*",
        rf"ছড়িয়ে|ছড়াচ্ছ|(?:সারা|পুরো) (?:শরীর|গা)[^ .]* {_GAP}(?:লাল|দানা|র্যাশ|চুলক)",
    ),
    WarningSign.CHANGED_MOLE.value: (r"\bmoles?\b|\bbleeding spot",),
    WarningSign.DEEP_PAINFUL_SPOTS.value: (
        r"\bcyst(?:s|ic)?\b|\bnodul|\bdeep painful|\bpainful lump",
    ),
    WarningSign.ACNE_NOT_BETTER.value: (r"\bacne (?:is )?not better|\bstill have acne",),
    PRODUCT_REACTION: (
        r"\bwidespread redness|\bred all over|\b(?:intense|unbearable) itch|\bitching badly",
        r"\bsevere pain|\bvery painful|\bexcruciating",
    ),
}


def plain_words(message: str) -> str:
    """Lower-case words with single spaces; a dot stands for the end of a sentence."""
    text = unicodedata.normalize("NFC", message.casefold().replace("’", "'"))
    text = re.sub("[\u200c\u200d]", "", text)  # invisible joiners inside Bangla words
    text = re.sub(r"[.,;:!?\n\u0964]+", " . ", text)
    return " ".join(re.findall(r"[a-z0-9'\u0980-\u09ff]+|\.", text))


_PATTERNS = {
    sign: re.compile("|".join(unicodedata.normalize("NFC", p) for p in patterns))
    for sign, patterns in _SIGNS.items()
}


def keyword_signs(message: str) -> tuple[str, ...]:
    """The warning signs a message may mention, in the order of REACTION_SIGN_RULE."""
    text = _HARMLESS.sub(" . ", plain_words(message))
    return tuple(sign for sign, pattern in _PATTERNS.items() if pattern.search(text))
