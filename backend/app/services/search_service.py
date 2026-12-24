"""The B1 search pipeline (doc 02): "replace" for one category, "from scratch" for four.

Runs inside the request and reads only the database (D-28). A run is saved only when the search
finishes, so an error leaves nothing half done.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from app.domain.ai_checks import RankedPick
from app.domain.goal_fit import follows_goal
from app.domain.product import Product, product_keys
from app.domain.product_filters import (
    PRICE_ORDER_NOTE,
    Constraints,
    apply_preferences,
    code_reason,
    fixed_cautions,
    has_current_data,
    price_order,
    rejection,
)
from app.domain.records import (
    Recommendation,
    RoutineItem,
    SearchMode,
    SearchRun,
    SearchStatus,
)
from app.domain.routine_composer import entry_of
from app.domain.routine_item_rules import RoutineStatus
from app.domain.routine_rules import (
    SEARCHABLE_CATEGORIES,
    Category,
    RoutineEntry,
    added_findings,
    breaks_unknown_rule,
)
from app.domain.safety_outcome import Exclusions, StoredAssessment
from app.services.ai_service import AiService
from app.services.ports import Repos
from app.services.profile_service import StoredProfile
from app.services.refusal import Refused, not_found
from app.services.routine_context import (
    COUNTED,
    constraints_for,
    entry_of_item,
    exclusions_of,
    products_of,
    typed_key,
)
from app.services.scratch_builder import build_scratch
from app.services.shortlist_steps import AI_UNAVAILABLE, kept_payload, shortlist_many, skin_payload

SEARCHES_PER_HOUR = 10
TOP = 3
UNAVAILABLE = "Product information is unavailable right now."
NO_MATCH = "No safe match within your limits. You could raise your budget or try another category."


@dataclass(frozen=True)
class SearchView:
    run: SearchRun
    recommendations: list[Recommendation]
    products: dict[UUID, Product]
    expired: bool


@dataclass(frozen=True)
class _Setup:
    profile: StoredProfile
    exclusions: Exclusions
    constraints: Constraints


class SearchService:
    def __init__(self, repos: Repos, ai: AiService, now: datetime) -> None:
        self._repos = repos
        self._ai = ai
        self._now = now

    def _setup(
        self, user_id: UUID, assessment: StoredAssessment, *, limited: bool = True
    ) -> _Setup:
        stored = self._repos.profiles.get(user_id)
        if stored is None:
            raise Refused(
                409, "profile_required", "Please fill in your profile first.", "Open your profile."
            )
        since = self._now - timedelta(hours=1)
        if limited and self._repos.searches.count_since(user_id, since) >= SEARCHES_PER_HOUR:
            raise Refused(
                429, "too_many_searches", "You can search 10 times an hour.", "Try again later."
            )
        exclusions = exclusions_of(assessment)
        avoid = tuple(entry.text for entry in stored.profile.avoid_list)
        constraints = constraints_for(
            self._repos, user_id, exclusions, avoid, stored.profile.budget_bdt, self._now
        )
        return _Setup(stored, exclusions, constraints)

    def find(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        category: Category,
        replaces_item_id: UUID | None = None,
    ) -> list[Product]:
        """For the agent: every product of the category that passes all fixed filters."""
        setup = self._setup(user_id, assessment, limited=False)
        replaced = self._replaced(user_id, replaces_item_id)
        _, passed, _, _ = self._passing(user_id, setup, category, replaced)
        ordered = price_order(passed)
        if category is Category.TARGETED:
            goal = setup.profile.profile.top_goal
            ordered = sorted(ordered, key=lambda p: 0 if follows_goal(p, goal) else 1)
        return apply_preferences(ordered, setup.exclusions)

    def save_offer(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        products: Sequence[Product],
        replaces_item_id: UUID | None,
    ) -> SearchView:
        """For the agent: the products it wants to show, filtered again and saved as a search, so
        "choose" works as after any search."""
        setup = self._setup(user_id, assessment, limited=False)
        passing = {
            p.id
            for category in {p.category for p in products}
            for p in self.find(user_id, assessment, category, replaces_item_id)
        }
        shown = apply_preferences([p for p in products if p.id in passing], setup.exclusions)
        replaced = self._replaced(user_id, replaces_item_id)
        status = SearchStatus.DONE if shown else SearchStatus.NO_MATCH
        run = replace(
            self._run(user_id, assessment, setup, SearchMode.REPLACE, None, replaced),
            status=status,
            failure_reason=_failure(status),
        )
        recs = [self._rec(run.id, p, rank, setup, {}) for rank, p in enumerate(shown, 1)]
        recs = [replace(r, reason=r.reason.removesuffix(PRICE_ORDER_NOTE)) for r in recs]
        self._repos.searches.add(run, recs)
        return SearchView(run, recs, {p.id: p for p in shown}, expired=False)

    def replace_search(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        category: Category | None,
        replaces_item_id: UUID | None,
    ) -> SearchView:
        replaced = self._replaced(user_id, replaces_item_id)
        category = replaced.category if replaced else category
        if category is None or category not in SEARCHABLE_CATEGORIES:
            raise Refused(
                422,
                "cannot_replace_category",
                "A toner, essence or other product cannot be replaced yet.",
                "Choose a cleanser, moisturiser, sunscreen or targeted product.",
            )
        setup = self._setup(user_id, assessment)
        status, passed, kept, products = self._passing(user_id, setup, category, replaced)
        top: list[Product] = []
        picks: Mapping[UUID, RankedPick] = {}
        ai_used = False
        banners: list[str] = []
        if passed:
            ordered = price_order(passed)
            shortlisted = shortlist_many(
                self._ai,
                user_id,
                skin_payload(setup.profile.profile),
                kept_payload(kept, products),
                {category.value: ordered},
            )[category.value]
            ai_used, picks = shortlisted.ai_used, shortlisted.picks
            if not ai_used:
                banners.append(AI_UNAVAILABLE)
            top = apply_preferences(shortlisted.ordered, setup.exclusions)[:TOP]
        run = self._run(user_id, assessment, setup, SearchMode.REPLACE, category, replaced)
        run = replace(
            run,
            status=status,
            ai_used=ai_used,
            banners=tuple(banners),
            failure_reason=_failure(status),
        )
        recs = [self._rec(run.id, p, rank, setup, picks) for rank, p in enumerate(top, 1)]
        self._repos.searches.add(run, recs)
        return SearchView(run, recs, {p.id: p for p in top}, expired=False)

    def scratch_search(self, user_id: UUID, assessment: StoredAssessment) -> SearchView:
        setup = self._setup(user_id, assessment)
        items = self._repos.routine.for_user(user_id)
        taken = self._taken(items, products_of(self._repos, items))
        categories = [
            c
            for c in SEARCHABLE_CATEGORIES
            if not (c is Category.TARGETED and setup.exclusions.no_targeted_actives)
        ]
        pools: dict[str, list[Product]] = {}
        any_data = False
        for category in categories:
            candidates = self._repos.products.in_category(category)
            any_data = any_data or any(has_current_data(p, self._now) for p in candidates)
            _, passed = self._filter(candidates, setup.constraints, [], taken)
            ordered = price_order(passed)
            if category is Category.TARGETED:
                goal = setup.profile.profile.top_goal
                ordered = sorted(ordered, key=lambda p: 0 if follows_goal(p, goal) else 1)
            pools[category.value] = ordered
        run = self._run(user_id, assessment, setup, SearchMode.SCRATCH, None, None)
        if not any_data:
            run = replace(run, status=SearchStatus.FAILED, failure_reason=UNAVAILABLE)
            self._repos.searches.add(run, [])
            return SearchView(run, [], {}, expired=False)
        built = build_scratch(
            self._ai, user_id, skin_payload(setup.profile.profile), pools, setup.exclusions
        )
        status = SearchStatus.DONE if built.picks else SearchStatus.NO_MATCH
        run = replace(
            run,
            status=status,
            failure_reason=_failure(status),
            ai_used=built.ai_used,
            banners=built.banners,
            compose_reason=built.why_together,
            empty_slots={c: reason for c, reason in built.empty.items()},
        )
        recs = [
            replace(
                self._rec(run.id, product, 1, setup, built.reasons),
                time_of_day=entry_of(product).time_of_day,
                in_plan=True,
            )
            for product in built.picks
        ]
        self._repos.searches.add(run, recs)
        return SearchView(run, recs, {p.id: p for p in built.picks}, expired=False)

    def get(self, user_id: UUID, run_id: UUID) -> SearchView:
        run = self._repos.searches.get(user_id, run_id)
        if run is None:
            raise not_found("That search")
        recs = self._repos.searches.recommendations(run.id)
        products = self._repos.products.get_many([r.product_id for r in recs])
        return SearchView(run, recs, products, self.is_expired(user_id, run))

    def is_expired(self, user_id: UUID, run: SearchRun) -> bool:
        """A run is expired once the newest assessment or the profile version has changed."""
        newest = self._repos.assessments.newest(user_id)
        stored = self._repos.profiles.get(user_id)
        return (
            newest is None
            or newest.id != run.assessment_id
            or stored is None
            or stored.version != run.profile_version
        )

    def _replaced(self, user_id: UUID, item_id: UUID | None) -> RoutineItem | None:
        if item_id is None:
            return None
        item = self._repos.routine.get(user_id, item_id)
        if item is None:
            raise not_found("That product")
        return item

    def _passing(
        self, user_id: UUID, setup: _Setup, category: Category, replaced: RoutineItem | None
    ) -> tuple[SearchStatus, list[Product], list[RoutineItem], dict[UUID, Product]]:
        """The products of one category that pass every filter next to the kept routine."""
        items = self._repos.routine.for_user(user_id)
        products = products_of(self._repos, items)
        kept = [i for i in items if i.status in COUNTED and (not replaced or i.id != replaced.id)]
        kept_entries = [entry_of_item(i, products) for i in kept]
        taken = self._taken(items, products, replaced)
        candidates = self._repos.products.in_category(category)
        status, passed = self._filter(candidates, setup.constraints, kept_entries, taken)
        return status, passed, kept, products

    def _taken(
        self,
        items: list[RoutineItem],
        products: dict[UUID, Product],
        replaced: RoutineItem | None = None,
    ) -> set[str]:
        """Names of the products in the routine, typed ones too, and of the one being replaced
        (also when it is stopped): they are not offered."""
        keys: set[str] = set()
        for item in items:
            if item.status is RoutineStatus.STOPPED and (not replaced or item.id != replaced.id):
                continue
            if item.product_id and item.product_id in products:
                keys |= product_keys(products[item.product_id])
            elif name := typed_key(item.typed_name):
                keys.add(name)
        return keys

    def _filter(
        self,
        candidates: list[Product],
        constraints: Constraints,
        kept: list[RoutineEntry],
        taken: set[str],
    ) -> tuple[SearchStatus, list[Product]]:
        if not any(has_current_data(p, self._now) for p in candidates):
            return SearchStatus.FAILED, []
        passed = []
        for product in candidates:
            if product_keys(product) & taken or rejection(product, constraints) is not None:
                continue
            entry = entry_of(product)
            # The same rules "choose" checks, also for an empty routine: never offer a product
            # that cannot be chosen (a drying cleanser alone breaks R-BAL-01).
            if added_findings(kept, entry) or breaks_unknown_rule(kept, entry):
                continue
            passed.append(product)
        return (SearchStatus.DONE if passed else SearchStatus.NO_MATCH), passed

    def _run(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        setup: _Setup,
        mode: SearchMode,
        category: Category | None,
        replaced: RoutineItem | None,
    ) -> SearchRun:
        return SearchRun(
            id=uuid4(),
            user_id=user_id,
            mode=mode,
            category=category,
            replaces_item_id=replaced.id if replaced else None,
            assessment_id=assessment.id,
            profile_version=setup.profile.version,
            status=SearchStatus.DONE,
            failure_reason=None,
            ai_used=False,
            banners=(),
            created_at=self._now,
        )

    def _rec(
        self,
        run_id: UUID,
        product: Product,
        rank: int,
        setup: _Setup,
        picks: Mapping[UUID, RankedPick],
    ) -> Recommendation:
        pick = picks.get(product.id)
        ai_reason = pick.reason if pick else None
        ai_caution = pick.caution if pick else None
        has_avoid = bool(setup.constraints.avoid_texts)
        return Recommendation(
            id=uuid4(),
            search_run_id=run_id,
            product_id=product.id,
            category=product.category,
            rank=rank,
            reason=ai_reason or code_reason(product, has_avoid),
            reason_is_ai=ai_reason is not None,
            cautions=fixed_cautions(product, setup.exclusions),
            ai_caution=ai_caution,
        )


def _failure(status: SearchStatus) -> str | None:
    if status is SearchStatus.FAILED:
        return UNAVAILABLE
    if status is SearchStatus.NO_MATCH:
        return NO_MATCH
    return None
