"""The agent's tools (feature 26). Each one is existing app code with every fixed filter on.

The agent only sees products that passed, by a number that is valid for this question. There is no
tool that switches a filter off, chooses a product or changes the routine. Results never carry a
safety answer, the avoid list or the reason a product is missing (D-05).
"""

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.domain.agent_checks import MAX_SHOWN, invented_claim
from app.domain.compatibility import pair_problems
from app.domain.concern_fit import NEED_WORDS, amount_of, fit_of, needs_of
from app.domain.how_to_use import InUse, how_to_text
from app.domain.ingredient_answer import (
    INGREDIENT_START,
    SUNSCREEN_FIRST,
    WITH_SHOWN,
    Beside,
    beside_text,
    fits_text,
    goal_of,
    in_list_text,
    in_use,
    name_ingredient,
    names_it,
    needs_sunscreen_first,
    no_text,
    options_for,
    pair_text,
    reasons_against,
    unchecked_ingredient,
)
from app.domain.ingredient_explainer import explain
from app.domain.ingredient_parser import normalise_name
from app.domain.product import Product, clean_text, normalise_product_name, product_keys
from app.domain.product_filters import price_order
from app.domain.product_search import match_words, name_key, names_in, shortened_in
from app.domain.records import RoutineItem
from app.domain.request_words import concerns_in, names_a_kind
from app.domain.routine_item_rules import RoutineStatus
from app.domain.routine_rules import SEARCHABLE_CATEGORIES, Category
from app.domain.safety_outcome import StoredAssessment
from app.domain.skin_profile import Concern
from app.reference.concern_knowledge import Known
from app.reference.product_reviews import notes_for
from app.services.agent_team import goals_in_words
from app.services.live_check import LiveCheck, with_new_list
from app.services.ports import Repos, ToolCall, ToolSpec
from app.services.refusal import Refused
from app.services.routine_context import (
    COUNTED,
    entry_of_item,
    health_of,
    item_names,
    products_of,
)
from app.services.routine_service import RoutineService
from app.services.search_service import SearchService, SearchView
from app.services.shortlist_steps import pool_for_ai, skin_payload

FOUND = 5
INGREDIENTS_SENT = 6
KIND_WORDS = {
    Category.CLEANSER: "cleansers",
    Category.MOISTURISER: "moisturisers",
    Category.SUNSCREEN: "sunscreens",
    Category.TARGETED: "serums and treatments",
}
ANY = "ANY"  # no kind was named: the best one of each of these
ANY_KINDS = (Category.CLEANSER, Category.TARGETED, Category.MOISTURISER)
OPTIONS_TRIED = 3  # other ingredients looked for in the shop when one is ruled out
# A leave-on product first: a cleanser is washed off again.
WITH_IT_IN = (Category.TARGETED, Category.MOISTURISER, Category.SUNSCREEN, Category.CLEANSER)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+")
_PART = re.compile(r"(?<=[.!?;])\s+|\s+(?=- )")  # a sentence, or a line of a list
_ABOUT_REVIEWS = re.compile(r"complain|review|buyers?", re.IGNORECASE)
_NO_REVIEWS = re.compile(
    r"\bno (buyer |customer )?reviews?\b|\bnot? have (any )?(buyer )?reviews?\b"
)
_SAYS_MORE = re.compile(r"\b(but|though|although|while|however)\b|;", re.IGNORECASE)


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoArgs(_Args):
    pass


_Concern = Literal[
    "breakouts",
    "dark_marks",
    "dryness",
    "oiliness",
    "uneven_dull",
    "fine_lines",
    "sun_protection",
]


class FindArgs(_Args):
    category: Literal["CLEANSER", "MOISTURISER", "SUNSCREEN", "TARGETED", "ANY"]
    max_price_bdt: int = Field(default=0, ge=0)  # 0: only the user's own budget
    ingredient: str = Field(default="", max_length=60)
    concerns: list[_Concern] = Field(default_factory=list)  # empty: the goals in the profile
    replaces: int = Field(default=0, ge=0)  # 0: replaces nothing
    cheaper: bool = False  # than what the chat showed before
    more: bool = False  # only what the chat did not show yet


class BuildArgs(_Args):
    concerns: list[_Concern] = Field(default_factory=list)


class CheckArgs(_Args):
    product_number: int = Field(default=0, ge=0)
    name: str = Field(default="", max_length=100)
    ingredient: str = Field(default="", max_length=60)


class HowToArgs(_Args):
    product_number: int = Field(default=0, ge=0)  # 0: the products the user already has


class IngredientArgs(_Args):
    name: str = Field(min_length=1, max_length=60)
    with_ingredient: str = Field(default="", max_length=60)
    with_suggested: bool = False


class AnswerArgs(_Args):
    text: str
    product_numbers: list[int] = Field(default_factory=list)
    topic: Literal["products", "general", "emergency", "reaction", "health"] = "products"


def _spec(name: str, description: str, args: type[_Args]) -> ToolSpec:
    def slim(value: Any) -> Any:
        """The schema without the titles pydantic adds: they only cost tokens."""
        if isinstance(value, dict):
            return {k: slim(v) for k, v in value.items() if k != "title"}
        return value

    return ToolSpec(name, description, slim(args.model_json_schema()))


ANSWER_TOOL = _spec(
    "give_answer",
    "Finish. text: the reply. product_numbers: up to 3 products to show as cards.",
    AnswerArgs,
)
TOOLS = (
    _spec(
        "look_at_my_routine",
        "The user's skin, goal, budget, numbered products in use, and clashes between them.",
        NoArgs,
    ),
    _spec(
        "find_products",
        "Up to 5 products, best first, that already fit the user, the budget and the routine. Two "
        "other agents rank them by concern and compare them with the user's products. Gives which "
        "ingredient helps with which concern, and what buyers liked and disliked. TARGETED means "
        "serums and treatments. ANY: the best cleanser, serum and moisturiser, when the user "
        "names no kind. concerns: every one the user names. ingredient: only products with it, "
        "and only if the user asks for that ingredient. replaces: the number of a routine "
        "product to replace. "
        "cheaper: true if the user wants it cheaper than what you showed before. "
        "more: true if the user wants more or other products than you showed before.",
        FindArgs,
    ),
    _spec(
        "check_product",
        "Main ingredients, what they do and reviews. Use name when the user names a product, and "
        "product_number for a product from find_products. If it gives several, call it again "
        "with the full name of the one the user means, or add the kind (sunscreen) to the words. "
        "ingredient: only if the user asks whether this product has that ingredient in it. Code "
        "then reads the whole list, shows the answer and ends your work.",
        CheckArgs,
    ),
    _spec(
        "how_to_use",
        "Shows the user our fixed rules on how, when, how often and in what order to use products, "
        "and ends your work. Only if the user asks how or when to use something. "
        "product_number: a product from find_products or check_product. Leave "
        "it out for every product the user already has, also when they name it (my retinol serum).",
        HowToArgs,
    ),
    _spec(
        "check_ingredient",
        "For a question about an ingredient (retinol, vitamin C, niacinamide), not about what is "
        "in one product (that is check_product): what it does, "
        "whether it suits the user, whether they can start it, and what it goes with. Not for how, "
        "when or how often to use something they have: that is how_to_use. Fixed code shows the "
        'whole answer and ends your work. with_ingredient: a second one, for "can I use these '
        'together". with_suggested: true when the user asks about it next to the products you '
        "suggested before.",
        IngredientArgs,
    ),
    _spec(
        "build_routine",
        "Build a complete new routine with a team of agents. Only if the user asks for a whole "
        "routine. concerns: every one the user names.",
        BuildArgs,
    ),
    ANSWER_TOOL,
)


@dataclass(frozen=True)
class Offered:
    product: Product
    replaces_item_id: UUID | None


class ToolProblem(Exception):
    """A wrong tool call. The agent reads the message and may try again."""


class AgentTools:
    def __init__(
        self,
        repos: Repos,
        searches: SearchService,
        user_id: UUID,
        assessment: StoredAssessment,
        shown: Sequence[Sequence[Product]] = (),
        live: LiveCheck | None = None,
        asked: Sequence[str] = (),
    ) -> None:
        self._repos = repos
        self._searches = searches
        self._user_id = user_id
        self._assessment = assessment
        self._shown = shown  # by each earlier answer of this chat, the newest first
        self._live = live  # None: the sample products have no shop
        self._newest = asked[-1] if asked else ""
        self._request = _request_of(asked)
        self._concerns = _newest_concerns(asked)
        self._questioned: set[str] = set()  # what the AI chose by itself, asked about once
        self._searched: set[str] = set()  # the kinds, ANY is one search
        self._done: set[tuple[str, str]] = set()
        self.offered: dict[int, Offered] = {}
        self._not_offered: list[Product] = []  # looked up by name, but it may not be suggested
        self.last_found: list[int] = []
        self._found: dict[Category, list[int]] = {}  # the newest search of each kind
        self._none_passed = ""  # what code says when the newest search gave nothing
        self._all_passed: set[UUID] = set()  # by the newest search
        self._sure_how = False  # how_to_use was questioned once
        self._asked_about: list[int] = []  # looked up by name, and it may be suggested
        self.steps: list[str] = []  # what the user sees under "What I did"
        self.plan: SearchView | None = None
        self.goals = self._concerns  # the concerns named in the chat
        self.notes: dict[UUID, str] = {}  # what the compatibility agent found
        self.written: tuple[str, list[int]] | None = None  # a text by code, and its cards

    def run(self, call: ToolCall) -> str:
        try:
            result = self._run(call)
        except ToolProblem as problem:
            result = {"error": str(problem)}
        except Refused as refused:
            result = {"error": refused.message}
        return json.dumps(result, ensure_ascii=False)

    def _run(self, call: ToolCall) -> dict[str, Any]:
        runs: dict[str, tuple[type[_Args], Callable[[Any], dict[str, Any]]]] = {
            "look_at_my_routine": (NoArgs, self._routine),
            "find_products": (FindArgs, self._find),
            "check_product": (CheckArgs, self._check),
            "how_to_use": (HowToArgs, self._how_to),
            "check_ingredient": (IngredientArgs, self._ingredient),
            "build_routine": (BuildArgs, self._build),
        }
        if call.name not in runs:
            raise ToolProblem("There is no such tool.")
        model, run = runs[call.name]
        args = parse_args(model, call.arguments)
        key = (call.name, args.model_dump_json())
        if key in self._done:
            raise ToolProblem("You already did this. Use that result, or give_answer.")
        self._done.add(key)
        return run(args)

    def _items(self) -> list[RoutineItem]:
        return [i for i in self._repos.routine.for_user(self._user_id) if i.status in COUNTED]

    def _routine(self, _: NoArgs) -> dict[str, Any]:
        stored = self._repos.profiles.get(self._user_id)
        if stored is None:
            raise ToolProblem("There is no profile.")
        view = RoutineService(self._repos).view(self._user_id)
        self.steps.append("Looked at your skin details and routine")
        # view.warnings come from the safety answers, so they are left out on purpose.
        return {
            "skin": skin_payload(stored.profile),
            "budget_bdt_per_product": stored.profile.budget_bdt,
            "products_in_use": [
                {
                    "number": number,
                    "name": clean_text(view.labels[item.id], 100),
                    "category": item.category.value,
                    "used": item.time_of_day.value,
                }
                for number, item in enumerate(self._items(), 1)
            ],
            "clashes": [reason for found in view.check.findings for reason in found.reasons],
        }

    def _find(self, args: FindArgs) -> dict[str, Any]:
        self._question(args)
        items = self._items()
        if args.replaces > len(items):
            raise ToolProblem("No routine product has this number. Use look_at_my_routine.")
        replaced = items[args.replaces - 1] if args.replaces else None
        if replaced and replaced.category != args.category:
            raise ToolProblem("The product to replace is in another category.")
        replaces_id = replaced.id if replaced else None
        self.goals = self._goals_with(args.concerns)
        kinds = self._kinds(args)
        wanted = normalise_name(args.ingredient)
        lowest = self._lowest_before(kinds) if args.cheaper else {}
        kinds = tuple(lowest) or kinds
        seen = {p.id for shown in self._shown for p in shown} if args.more else set()

        def at_any_price(kind: Category) -> list[Product]:
            found = self._searches.find(
                self._user_id, self._assessment, kind, replaces_id, self.goals
            )
            fits = [p for p in found if not wanted or _has_ingredient(p, wanted)]
            return [p for p in fits if p.id not in seen]

        def in_limit(products: list[Product]) -> list[Product]:
            if args.max_price_bdt:
                products = [p for p in products if (p.price_bdt or 0) <= args.max_price_bdt]
            if lowest:
                products = [p for p in products if (p.price_bdt or 0) < lowest[p.category]]
            return products

        every = {kind: at_any_price(kind) for kind in kinds}
        passed = {kind: in_limit(products) for kind, products in every.items()}
        count = sum(map(len, passed.values()))
        cheapest = {kind: price_order(products) for kind, products in every.items()}
        note = "None at that price. These are the cheapest that pass."
        limit = f" under {args.max_price_bdt} taka" if args.max_price_bdt else ""
        if lowest:
            cheapest = {}  # they were shown already, or cost more
            than = f"{next(iter(lowest.values()))} taka" if len(lowest) == 1 else "before"
            note = f"Nothing cheaper than {than} passes with these words. Say so."
            limit = f" cheaper than {than}"
        if seen:
            cheapest = {}  # the user asked for more of the same, not for another price
            note = "Everything that passes was shown already. Say so."
        team_steps: tuple[str, ...] = ()
        pools = passed if count else cheapest

        def now(kind: Category) -> list[Product]:
            return in_limit(at_any_price(kind)) if count else at_any_price(kind)

        if args.category == ANY:
            shown, checks = self._best_of_each(pools, now)
            team_steps = (self._ordered_step(count),) if count else ()
        elif count:
            [kind] = kinds
            advice = self._searches.advice(
                self._user_id, self._assessment, kind, passed[kind], replaces_id, self.goals
            )
            self.notes |= advice.notes
            team_steps = advice.steps
            pool = pool_for_ai(advice.ordered, len(advice.ordered))
            shown, checks = self._at_the_shop(pool, lambda: now(kind), FOUND)
        else:  # nothing at that price: then the price matters most
            [kind] = kinds
            shown, checks = self._at_the_shop(pools.get(kind, []), lambda: now(kind), MAX_SHOWN)
        gone = any(pools.values()) and not shown  # they passed until the shop was asked
        if gone:
            count = 0
            note = "None of the best ones passed the check at the shop just now. Say so."
        self.last_found = [self._number(p, replaces_id) for p in shown]
        for kind in kinds:
            self._found[kind] = [n for n in self.last_found if self._kind_of(n) is kind]
        self._searched.add(args.category)
        self._all_passed = {p.id for products in passed.values() for p in products if count}
        kind_name = "products" if args.category == ANY else f"{args.category.lower()} products"
        word = f" with {clean_text(args.ingredient, 60)}" if wanted else ""
        what = f"{KIND_WORDS[kinds[0]] if args.category != ANY else 'products'}{word}{limit}"
        self._none_passed = ""
        if seen and not count and not gone:
            self._none_passed = f"You have seen all the {what} that passed your checks."
        elif not count and not args.cheaper and not gone:
            self._none_passed = self._nothing_text(kinds, wanted, args.max_price_bdt, what)
        self.steps.append(f"Searched {kind_name}{word}{limit}: {count} passed every check")
        self.steps += [*team_steps, *checks]
        return {
            "passed": count,
            **({"note": note} if not count and (any(every.values()) or lowest or seen) else {}),
            "products": [
                self._short(n, p, wanted) for n, p in zip(self.last_found, shown, strict=True)
            ],
        }

    def _question(self, args: FindArgs) -> None:
        """The AI must not choose a kind or an ingredient that the user did not name. It is asked
        about once: the user may have named it in words that code does not know."""
        problem = ""
        if args.category == ANY and args.replaces:
            raise ToolProblem("Give the category of the product to replace.")
        again = args.more or args.cheaper or args.replaces  # follows what was shown or is in use
        if args.category == ANY:
            if not again and names_a_kind(self._newest):
                problem = "The user named a kind of product. Use its category, not ANY."
        elif not again and self._request and not names_a_kind(self._request):
            problem = "The user named no kind of product. Use category ANY."
        if args.ingredient and self._request and not names_it(self._request, args.ingredient):
            ingredient = clean_text(args.ingredient, 60)
            problem += f' The user did not ask for "{ingredient}". Leave ingredient out.'
        if problem and problem not in self._questioned:
            self._questioned.add(problem)
            self._done.discard(("find_products", args.model_dump_json()))
            raise ToolProblem(f"{problem.strip()} Only if they did, in other words: call it again.")

    def _goals_with(self, concerns: Sequence[str]) -> tuple[Concern, ...]:
        """Every concern the user named. The AI may add one that code did not read, but not a goal
        of the profile: that one counts already, and less."""
        extra = [Concern(name) for name in concerns]
        if self._concerns and (stored := self._repos.profiles.get(self._user_id)):
            own = (stored.profile.top_goal, *stored.profile.other_concerns)
            extra = [concern for concern in extra if concern not in own]
        return tuple(dict.fromkeys([*self._concerns, *extra]))

    def _kinds(self, args: FindArgs) -> tuple[Category, ...]:
        if args.category != ANY:
            return (Category(args.category),)
        only_sun = self.goals == (Concern.SUN_PROTECTION,)
        return (Category.SUNSCREEN,) if only_sun else ANY_KINDS

    def _kind_of(self, number: int) -> Category:
        return self.offered[number].product.category

    def _ordered_step(self, count: int) -> str:
        """The helper agents do not look at three kinds at once: that is six calls to the AI."""
        stored = self._repos.profiles.get(self._user_id)
        assert stored is not None  # the search needed it
        words = goals_in_words(needs_of(stored.profile, self.goals))
        return f"Knowledge base: ordered {count} products for {words}"

    def _best_of_each(
        self,
        pools: Mapping[Category, Sequence[Product]],
        passing: Callable[[Category], list[Product]],
    ) -> tuple[list[Product], list[str]]:
        """The best one of each kind that goes with those already taken."""
        shown: list[Product] = []
        for place, (kind, products) in enumerate(pools.items()):
            pool = [p for p in products if not pair_problems([*shown, p])]
            if self._live is None:
                shown += pool[:1]
            else:
                shown += self._live.first_of(pool, partial(passing, kind), new=place == 0)
        return shown, self._live.lines(shown) if self._live and pools else []

    def _nothing_text(self, kinds: Sequence[Category], wanted: str, most: int, what: str) -> str:
        """For the user, never with the reason."""
        any_there = any(
            p.in_stock
            and (not most or (p.price_bdt or most + 1) <= most)
            and (not wanted or _has_ingredient(p, wanted))
            for kind in kinds
            for p in self._repos.products.in_category(kind)
        )
        said = (
            f"None of our {what} passed your checks."
            if any_there
            else f"There are no {what} in our list."
        )
        return f"{said} These are the cheapest that pass." if self.last_found else said

    def none_passed(self) -> tuple[str, list[int]] | None:
        """The answer when the only search gave nothing: the AI tends to write "no information"."""
        if not self._none_passed or len(self._searched) != 1 or self._asked_about:
            return None
        return self._none_passed, self.last_found[:MAX_SHOWN]

    def more_than(self, numbers: list[int]) -> int:
        """How many others passed the same search. Only when the cards are all from it."""
        cards = {self.offered[number].product.id for number in numbers}
        if not cards or len(self._searched) != 1 or not cards <= self._all_passed:
            return 0
        return len(self._all_passed - cards)

    def _at_the_shop(
        self, pool: Sequence[Product], passing: Callable[[], Sequence[Product]], size: int
    ) -> tuple[list[Product], list[str]]:
        """The first of the pool that pass now, and what the user reads about the check."""
        if self._live is None:
            now = {p.id for p in passing()}
            return [p for p in pool if p.id in now][:size], []
        shown, steps = self._live.best(pool, passing, size)
        for id_ in with_new_list(pool, shown):
            self.notes.pop(id_, None)
        return shown, steps

    def _lowest_before(self, kinds: Sequence[Category]) -> dict[Category, int]:
        """For each kind the cheapest product in the newest answer that named one."""
        lowest: dict[Category, int] = {}
        for kind in kinds:
            for shown in self._shown:
                if prices := [p.price_bdt for p in shown if p.category is kind and p.price_bdt]:
                    lowest[kind] = min(prices)
                    break
        if not lowest:
            raise ToolProblem(
                "No product of this kind was shown before. Use max_price_bdt instead."
            )
        return lowest

    def unfinished(self) -> list[int]:
        """What to show when the AI gives no answer: the products the user named, or the best of
        each kind it looked for."""
        if self._asked_about:
            return list(dict.fromkeys(self._asked_about))[:MAX_SHOWN]
        kinds = [numbers for numbers in self._found.values() if numbers]
        if len(kinds) == 1:
            return kinds[0][:MAX_SHOWN]
        return [numbers[0] for numbers in kinds][:MAX_SHOWN]

    def _number(self, product: Product, replaces_item_id: UUID | None) -> int:
        offer = Offered(product, replaces_item_id)
        for number, known in self.offered.items():
            if (known.product.id, known.replaces_item_id) == (product.id, replaces_item_id):
                self.offered[number] = offer  # its price may be newer
                return number
        number = len(self.offered) + 1
        self.offered[number] = offer
        return number

    def _short(self, number: int, product: Product, wanted: str) -> dict[str, Any]:
        names = product.ingredients or ()
        if wanted:  # the ingredient that was asked for comes first
            names = tuple(sorted(names, key=lambda n: wanted not in normalise_name(n)))
        names = names[:INGREDIENTS_SENT]
        return {
            "number": number,
            "name": clean_text(product.display_name, 100),
            "price_bdt": product.price_bdt,
            "main_ingredients": [clean_text(name, 60) for name in names],
            **self._why(product),
            **_reviews(product),
        }

    def _why(self, product: Product) -> dict[str, Any]:
        """What helps with what, from the knowledge base, and the compatibility note."""
        stored = self._repos.profiles.get(self._user_id)
        if stored is None:
            return {}
        fit = fit_of(product, needs_of(stored.profile, self.goals))
        helps = [
            f"{NEED_WORDS[m.need]}: {m.ingredient} ({m.evidence} evidence)" for m in fit.matches
        ]
        note = self.notes.get(product.id)
        return {"helps": helps or "nothing for these concerns"} | (
            {"next_to_your_products": note} if note else {}
        )

    def together_note(self, numbers: list[int]) -> str:
        """Never left to the AI: two shown products of different kinds that clash."""
        problems = pair_problems([self.offered[number].product for number in numbers])
        return f" {' '.join(problems)}" if problems else ""

    def _check(self, args: CheckArgs) -> dict[str, Any]:
        if args.product_number:
            product = self._offer(args.product_number).product
            number = args.product_number
        elif args.name.strip():
            matches = self._named(args.name)
            if not matches:
                self.steps.append("Looked for a product by name: not in our catalogue")
                return {"found": False}
            # The same product in another size is no reason to ask.
            if len({(match.category, name_key(match.display_name)) for match in matches}) > 1:
                return {
                    "found": True,
                    "note": "These words fit several products. If the chat says which one the user "
                    "means, call check_product again with the full name. If not, ask the user "
                    "with give_answer which of these it is.",
                    "several": [
                        {"name": clean_text(m.display_name, 100), "category": m.category.value}
                        for m in matches
                    ],
                }
            product = matches[0]
            kind = product.category
            passing: list[Product] = []
            if kind in SEARCHABLE_CATEGORIES:
                # The page is opened also when it does not pass: it may be back in stock.
                passing, checks = self._at_the_shop(
                    [product], lambda: self._searches.find(self._user_id, self._assessment, kind), 1
                )
                self.steps += checks
            if not passing:
                product = self._repos.products.get(product.id) or product  # read again just now
                self._not_offered.append(product)
                if args.ingredient.strip():
                    return self._in_list(product, args.ingredient, [])
                name = clean_text(product.display_name, 100)
                self.steps.append(f"Checked {name}: we cannot suggest it to you now")
                note = "In our catalogue, but not suggested to this user now. Reason not shared."
                result = {"found": True, "name": name, "can_suggest": False, "note": note}
                return result | _reviews(product)
            product = passing[0]
            number = self._number(product, None)
            self._asked_about.append(number)
        else:
            raise ToolProblem("Give a product_number or a name.")
        if args.ingredient.strip():
            return self._in_list(product, args.ingredient, [number])
        known = [e for e in explain(product.ingredients or (), ()) if e.known][:INGREDIENTS_SENT]
        self.steps.append(f"Checked the ingredients of {clean_text(product.display_name, 100)}")
        return {
            "number": number,
            "name": clean_text(product.display_name, 100),
            "price_bdt": product.price_bdt,
            "can_suggest": True,
            "note": "It passed every check for this user and fits the budget and the routine. "
            "These are only its main ingredients.",
            **self._why(product),
            **_reviews(product),
            "ingredients": {clean_text(e.label_name, 60): e.does for e in known},
        }

    def _named(self, name: str) -> list[Product]:
        """The products these words can mean: a full name, or the one the chat showed last, or all
        that fit."""
        found = {p.id: p for p in self._repos.products.search_by_name(name.strip())}
        for shown in self._shown:  # the search stops at ten, so it may have missed these
            found |= {p.id: p for p in match_words(name, shown)}
        said = normalise_product_name(name)
        if exact := [p for p in found.values() if said in product_keys(p)]:
            return exact
        # The very words count more than a likely typo: "retinol" also finds "retinal".
        words = set(said.split())
        literal = {
            id_: p
            for id_, p in found.items()
            if words <= set(normalise_product_name(p.display_name).split())
        }
        found = literal or found
        for shown in self._shown:
            if before := [p for p in shown if p.id in found]:
                return before
        return list(found.values())

    def _in_list(self, product: Product, typed: str, numbers: list[int]) -> dict[str, Any]:
        """Code writes the answer. The AI does not hear it: the product may not have passed, and
        what is in it would give the reason (D-05)."""
        name = clean_text(product.display_name, 100)
        self.written = (in_list_text(name, product.ingredients, clean_text(typed, 60)), numbers)
        self.steps.append(f"Read the whole ingredient list of {name}")
        return {"done": True}

    def named_in(self, text: str) -> list[int]:
        """The products an answer names without giving their numbers."""
        numbers: dict[UUID, int] = {}
        for number, offer in self.offered.items():
            numbers.setdefault(offer.product.id, number)
        products = {offer.product.id: offer.product for offer in self.offered.values()}
        offered = list(products.values())
        named = {product.id for product in names_in(text, offered)}
        named |= {product.id for product in shortened_in(text, offered, self._not_offered)}
        return [number for id_, number in numbers.items() if id_ in named][:MAX_SHOWN]

    def with_named(self, numbers: list[int], text: str) -> list[int]:
        """The cards the AI asked for, then the other products its answer names, then those the
        user asked about: the AI often shortens their names."""
        cards: dict[UUID, int] = {}
        for number in [*numbers, *self.named_in(text), *self._asked_about]:
            cards.setdefault(self.offered[number].product.id, number)
        return list(cards.values())[:MAX_SHOWN]

    def with_each_kind(self, numbers: list[int]) -> tuple[list[int], str]:
        """A new request without a kind gets the best of each kind, also when the AI shows only
        one of them. "Which is the best one?" names no concern, so one is enough there."""
        if self._searched != {ANY} or not numbers or not concerns_in(self._newest):
            return numbers, ""
        every = list(dict.fromkeys([*numbers, *self.last_found]))[:MAX_SHOWN]
        added = len(every) > len(numbers)
        return every, " The best of the other kinds are on the cards too." if added else ""

    def invented(self, text: str, numbers: list[int]) -> str | None:
        """What the answer says about products that their shop data and reviews do not say."""
        for sentence in _SENTENCE.split(text):
            about = self.named_in(sentence) or numbers
            hidden = names_in(sentence, self._not_offered) or (self._not_offered and not about)
            if not about and not hidden:  # "it": the product the user asked about
                about = self._asked_about
            products = [self.offered[number].product for number in about if number in self.offered]
            claim = invented_claim(sentence, " ".join(map(_facts, products or self._not_offered)))
            if claim:
                return (
                    f'Our data does not say "{claim}" about these products. Leave it out, or write '
                    f"that we have no information about it."
                )
            # What did not pass confirms nothing: a "right" would give the reason away (D-05).
            lists = [None] if hidden else [p.ingredients for p in products]
            if lists and (typed := unchecked_ingredient(sentence, lists)):
                return (
                    f'Do not guess whether a product has "{typed}" in it. Call check_product with '
                    f'the name of the product and ingredient "{typed}": code reads the whole list.'
                )
        return None

    def not_suggested_note(self) -> str:
        """Never left to the AI: a product the user asked about that did not pass."""
        names = ", ".join(clean_text(p.display_name, 100) for p in self._not_offered)
        return (
            f" We do not suggest {names} to you now: it did not pass your checks." if names else ""
        )

    def with_review_note(self, text: str, numbers: list[int]) -> str:
        """An answer about complaints must not make "no reviews" sound like praise. The note names
        the products, so a sentence of the AI that only says the same is left out."""
        if not _ABOUT_REVIEWS.search(text):
            return text
        products = [self.offered[number].product for number in numbers]
        silent = [p.display_name for p in products if not notes_for(p.source_url)]
        if not silent:
            return text
        kept = [
            sentence
            for sentence in _PART.split(text)
            if not _NO_REVIEWS.search(sentence.lower()) or _SAYS_MORE.search(sentence)
        ]
        return " ".join([*kept, f"We have no buyer reviews for: {', '.join(silent)}."])

    def _offer(self, number: int) -> Offered:
        if number not in self.offered:
            raise ToolProblem("No product has this number. Use find_products first.")
        return self.offered[number]

    def _how_to(self, args: HowToArgs) -> dict[str, Any]:
        """Code writes the whole answer. It may hold "ask your doctor" (R-CUR-01), which follows
        from a safety answer, so the AI never sees the text (D-05)."""
        kinds = {offer.product.category for offer in self.offered.values()}
        if len(kinds) > 1 and not self._sure_how:  # it would end the work with one product
            self._sure_how = True
            self._done.discard(("how_to_use", args.model_dump_json()))
            raise ToolProblem(
                "Did the user ask how to use a product? If not, call give_answer and show one "
                "product of each kind. If yes, call how_to_use again."
            )
        if args.product_number:
            product = self._offer(args.product_number).product
            name = clean_text(product.display_name, 100)
            text = how_to_text([InUse(name, product.category, product.tags, new=True)], ())
            self.written = (text, [args.product_number])
        else:
            view = RoutineService(self._repos).view(self._user_id)
            warned = {warning.item_id for warning in view.warnings}
            entries = [
                (item, entry_of_item(item, view.products))
                for item in view.items
                if item.status in COUNTED
            ]
            used = [
                InUse(
                    clean_text(entry.label, 100),
                    entry.category,
                    entry.tags,
                    known=entry.known,
                    ask_doctor=entry.id in warned,
                    patch_testing=item.status is RoutineStatus.PATCH_TESTING,
                )
                for item, entry in entries
            ]
            problems = [
                reason
                for found in view.check.findings
                if not warned.intersection(found.item_ids)
                for reason in found.reasons
            ]
            self.written = (how_to_text(used, problems), [])
        self.steps.append("Looked up our rules for using products")
        return {"done": True}

    def _ingredient(self, args: IngredientArgs) -> dict[str, Any]:
        """Code writes the whole answer. A "no" follows from a safety answer, so the AI only hears
        that it is done (D-05)."""
        asked = [name_ingredient(args.name)]
        if args.with_ingredient.strip():
            asked.append(name_ingredient(args.with_ingredient))
        items = [item for item in asked if item]
        if len(items) < len(asked):
            self.steps.append("Looked in our ingredient knowledge base: not in there")
            return {
                "found": False,
                "note": "Not in our knowledge base. Use give_answer with topic general, and do "
                "not say whether it suits the user.",
            }
        stored = self._repos.profiles.get(self._user_id)
        if stored is None:
            raise ToolProblem("There is no profile.")
        item, second = items[0], items[1] if len(items) > 1 else None
        needs = needs_of(stored.profile)
        health = health_of(self._assessment)
        avoid = tuple(entry.text for entry in stored.profile.avoid_list)
        reasons = [reason for one in items for reason in reasons_against(one, health, avoid)]
        title = f"{INGREDIENT_START}{' and '.join(one.name for one in items)}:"
        numbers: list[int] = []
        if reasons:
            blocked = next(one for one in items if reasons_against(one, health, avoid))
            options = options_for(blocked, needs, health, avoid)
            option = options[0] if options else None
            products: list[Product] = []
            for one in options[:OPTIONS_TRIED]:  # rather one that the shop has
                if products := self._with(one):
                    option = one
                    break
            lines = [no_text(reasons, goal_of(blocked, needs), option)]
        else:
            routine, shown = self._in_routine(), self._shown_last() if args.with_suggested else []
            used = in_use(item, routine)
            beside = [
                beside_text(item, routine),
                beside_text(item, shown) or (WITH_SHOWN if shown else ""),
            ]
            text = "\n".join(filter(None, beside))
            pair = pair_text(item, second) if second else ""
            lines = [fits_text(item, needs, beside=text, used=used, pair=pair)]
            products = self._with(item.entry) if item.entry and not used else []
            if needs_sunscreen_first(item, routine):
                lines.append(SUNSCREEN_FIRST)
            elif not products and not used:
                lines.append("No product with it passed your checks, budget and routine now.")
        if products:
            numbers = [self._number(product, None) for product in products]
            has = option.name if reasons and option else item.name
            lines.append(f"The products below have {has} and passed your checks.")
        self.written = ("\n".join([title, *filter(None, lines)]), numbers)
        self.steps.append("Compared it with your safety check, avoid list and routine")
        return {"done": True}

    def _with(self, entry: Known) -> list[Product]:
        """Up to three to show, checked at the shop."""
        shown, checks = self._at_the_shop(
            self._having(entry), lambda: self._having(entry), MAX_SHOWN
        )
        self.steps += checks
        return shown

    def _having(self, entry: Known) -> list[Product]:
        """Products that pass every filter and have most of it, for the skin first."""
        found = [
            (product, amount)
            for category in WITH_IT_IN
            for product in self._searches.find(self._user_id, self._assessment, category)
            if (amount := amount_of(product, entry))
        ]
        most = max((amount for _, amount in found), default=0)
        return [product for product, amount in found if amount == most]

    def _in_routine(self) -> list[Beside]:
        items = self._items()
        products = products_of(self._repos, items)
        entries = [(entry_of_item(i, products), item_names(i, products)) for i in items]
        return [
            Beside(clean_text(e.label, 100), e.category, e.tags, names, e.known, e.time_of_day)
            for e, names in entries
        ]

    def _shown_last(self) -> list[Beside]:
        """The products of the newest search or answer."""
        newest = self._repos.searches.newest(self._user_id)
        recs = self._repos.searches.recommendations(newest.id) if newest else []
        return [
            Beside(clean_text(p.display_name, 100), p.category, p.tags, p.ingredients or ())
            for p in self._repos.products.get_many([rec.product_id for rec in recs]).values()
        ]

    def _build(self, args: BuildArgs) -> dict[str, Any]:
        self.goals = self._goals_with(args.concerns)
        self.plan = self._searches.scratch_search(self._user_id, self._assessment, self.goals)
        self.steps += self.plan.run.agent_steps
        return {"done": True}


def _request_of(asked: Sequence[str]) -> str:
    """The newest question, with those before it back to the one that names a kind or a concern:
    "show me more" or "which is best" is still about that one."""
    lines: list[str] = []
    for line in reversed(asked):
        lines.append(line)
        if names_a_kind(line) or concerns_in(line):
            break
    return " . ".join(reversed(lines))


def _newest_concerns(asked: Sequence[str]) -> tuple[Concern, ...]:
    """The concerns stay until the user names others."""
    return next((named for line in reversed(asked) if (named := concerns_in(line))), ())


def parse_args[A: _Args](model: type[A], raw: str) -> A:
    try:
        return model.model_validate_json(raw or "{}")
    except ValidationError as error:
        places = ", ".join(sorted({".".join(map(str, e["loc"])) or "JSON" for e in error.errors()}))
        raise ToolProblem(f"Wrong input: {places}.") from None


def _facts(product: Product) -> str:
    notes = (note.summary for note in notes_for(product.source_url))
    return " ".join([product.display_name, *(product.ingredients or ()), *notes])


def _reviews(product: Product) -> dict[str, Any]:
    notes = notes_for(product.source_url)
    liked = [note.summary for note in notes if note.liked]
    disliked = [note.summary for note in notes if not note.liked]
    if not notes:
        return {"reviews": "none"}  # said plainly, or the AI reads silence as "no complaints"
    return ({"liked": liked} if liked else {}) | ({"disliked": disliked} if disliked else {})


def _has_ingredient(product: Product, wanted: str) -> bool:
    names = (product.name, *(product.ingredients or ()))
    return any(wanted in normalise_name(name) for name in names)
