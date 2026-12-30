"""The B1 search pipeline (doc 02): "replace" for one category, "from scratch" for four.

Runs inside the request. It chooses from the database, and the best products are then checked at
the shop (D-40). A run is saved only when the search finishes, so an error leaves nothing half
done.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from app.domain.ai_checks import RankedPick
from app.domain.concern_fit import Fit, Needs, by_fit, fit_of, needs_of
from app.domain.product import Product, product_keys
from app.domain.product_filters import (
    Constraints,
    apply_preferences,
    code_reason,
    fixed_cautions,
    has_current_data,
    rejection,
)
from app.domain.records import (
    Recommendation,
    RoutineItem,
    SearchMode,
    SearchRun,
    SearchStatus,
)
from app.domain.routine_composer import entry_of, fits_in_a_plan
from app.domain.routine_item_rules import RoutineStatus
from app.domain.routine_rules import (
    SEARCHABLE_CATEGORIES,
    Category,
    RoutineEntry,
    added_findings,
    breaks_unknown_rule,
)
from app.domain.safety_outcome import Exclusions, StoredAssessment
from app.domain.skin_profile import Concern
from app.services.agent_team import TeamAdvice, advise
from app.services.ai_service import AiService
from app.services.live_check import LiveCheck, with_new_list
from app.services.ports import Repos
from app.services.profile_service import StoredProfile
from app.services.refusal import Refused, not_found
from app.services.routine_context import (
    COUNTED,
    constraints_for,
    entry_of_item,
    exclusions_of,
    item_label,
    products_of,
    typed_key,
)
from app.services.routine_graph import build_routine
from app.services.routine_live_check import check_routine
from app.services.shortlist_steps import AI_UNAVAILABLE, skin_payload

SEARCHES_PER_HOUR = 10
TOP = 3
UNAVAILABLE = "Product information is unavailable right now."
NO_MATCH = "No match within your limits. You could raise your budget or try another category."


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


@dataclass(frozen=True)
class _Found:
    status: SearchStatus
    products: list[Product]
    kept: list[RoutineItem]  # the routine without the product being replaced
    kept_products: dict[UUID, Product]
    clashing: int  # passed every other filter, but would clash


class SearchService:
    def __init__(
        self, repos: Repos, ai: AiService, now: datetime, live: LiveCheck | None = None
    ) -> None:
        self._repos = repos
        self._ai = ai
        self._now = now
        self._live = live  # None: the sample products have no shop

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
        goals: Sequence[Concern] = (),
    ) -> list[Product]:
        """For the agent: every product of the category that passes all fixed filters, the best
        fit for the user's concerns first."""
        setup = self._setup(user_id, assessment, limited=False)
        replaced = self._replaced(user_id, replaces_item_id)
        passed = self._passing(user_id, setup, category, replaced).products
        ordered = by_fit(passed, needs_of(setup.profile.profile, goals))
        return apply_preferences(ordered, setup.exclusions)

    def advice(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        category: Category,
        pool: Sequence[Product],
        replaces_item_id: UUID | None,
        goals: Sequence[Concern],
    ) -> TeamAdvice:
        """For the agent: its two helpers look at products that `find` gave."""
        setup = self._setup(user_id, assessment, limited=False)
        replaced = self._replaced(user_id, replaces_item_id)
        found = self._passing(user_id, setup, category, replaced)
        return self._advise(user_id, setup, category, pool, found, goals)

    def _advise(
        self,
        user_id: UUID,
        setup: _Setup,
        category: Category,
        pool: Sequence[Product],
        found: "_Found",
        goals: Sequence[Concern] = (),
    ) -> TeamAdvice:
        profile = setup.profile.profile
        advice = advise(
            self._ai,
            user_id,
            category,
            skin_payload(profile, goals),
            needs_of(profile, goals),
            pool,
            found.kept,
            found.kept_products,
        )
        ordered = apply_preferences(advice.ordered, setup.exclusions)
        steps = advice.steps
        if found.kept:
            left_out = (
                f"{found.clashing} left out because they clash with your products"
                if found.clashing
                else "no clash with your products"
            )
            steps = (*steps, f"Fixed rules: {left_out}")
        return replace(advice, ordered=ordered, steps=steps)

    def save_offer(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        products: Sequence[Product],
        replaces_item_id: UUID | None,
        goals: Sequence[Concern] = (),
        notes: Mapping[UUID, str] | None = None,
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
        needs = needs_of(setup.profile.profile, goals)
        beside = self._beside(user_id, replaced)
        status = SearchStatus.DONE if shown else SearchStatus.NO_MATCH
        run = replace(
            self._run(user_id, assessment, setup, SearchMode.REPLACE, None, replaced),
            status=status,
            failure_reason=_failure(status),
        )
        recs = [
            self._rec(run.id, p, rank, setup, needs, {}, _joined(beside, (notes or {}).get(p.id)))
            for rank, p in enumerate(shown, 1)
        ]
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
        found = self._passing(user_id, setup, category, replaced)
        needs = needs_of(setup.profile.profile)
        advice = self._advise(user_id, setup, category, by_fit(found.products, needs), found)
        top, status = advice.ordered[:TOP], found.status
        checks: list[str] = []
        if self._live and top:
            top, checks = self._live.best(
                advice.ordered,
                lambda: self._passing(user_id, setup, category, replaced).products,
                TOP,
            )
            status = SearchStatus.DONE if top else SearchStatus.NO_MATCH
        old = with_new_list(advice.ordered, top)
        picks = {id_: pick for id_, pick in advice.picks.items() if id_ not in old}
        notes = {id_: note for id_, note in advice.notes.items() if id_ not in old}
        beside = self._beside(user_id, replaced)
        run = self._run(user_id, assessment, setup, SearchMode.REPLACE, category, replaced)
        run = replace(
            run,
            status=status,
            ai_used=advice.ai_used,
            banners=() if advice.ai_used or not top else (AI_UNAVAILABLE,),
            failure_reason=_failure(status),
            agent_steps=(*advice.steps, *checks),
        )
        recs = [
            self._rec(run.id, p, rank, setup, needs, picks, _joined(beside, notes.get(p.id)))
            for rank, p in enumerate(top, 1)
        ]
        self._repos.searches.add(run, recs)
        return SearchView(run, recs, {p.id: p for p in top}, expired=False)

    def scratch_search(
        self, user_id: UUID, assessment: StoredAssessment, goals: Sequence[Concern] = ()
    ) -> SearchView:
        setup = self._setup(user_id, assessment)
        profile = setup.profile.profile
        needs = needs_of(profile, goals)
        items = self._repos.routine.for_user(user_id)
        taken = self._taken(items, products_of(self._repos, items))
        categories = [
            c
            for c in SEARCHABLE_CATEGORIES
            if not (c is Category.TARGETED and setup.exclusions.no_targeted_actives)
        ]

        def load() -> tuple[dict[str, list[Product]], bool]:
            pools: dict[str, list[Product]] = {}
            any_data = False
            for category in categories:
                candidates = self._repos.products.in_category(category)
                any_data = any_data or any(has_current_data(p, self._now) for p in candidates)
                allowed = self._allowed(candidates, setup.constraints, taken)
                passed = by_fit([p for p in allowed if fits_in_a_plan(p)], needs)
                pools[category.value] = apply_preferences(passed, setup.exclusions)
            return pools, any_data

        pools, any_data = load()
        run = self._run(user_id, assessment, setup, SearchMode.SCRATCH, None, None)
        if not any_data:
            run = replace(run, status=SearchStatus.FAILED, failure_reason=UNAVAILABLE)
            self._repos.searches.add(run, [])
            return SearchView(run, [], {}, expired=False)
        built = build_routine(
            self._ai, user_id, skin_payload(profile, goals), needs, pools, setup.exclusions
        )
        if self._live and built.picks:
            built = check_routine(built, self._live, lambda: load()[0], needs)
        status = SearchStatus.DONE if built.picks else SearchStatus.NO_MATCH
        run = replace(
            run,
            status=status,
            failure_reason=_failure(status),
            ai_used=built.ai_used,
            banners=built.banners,
            compose_reason=built.why_together,
            empty_slots=dict(built.empty),
            agent_steps=built.steps,
        )
        recs = [
            replace(
                self._rec(
                    run.id, product, 1, setup, needs, built.reasons, built.notes.get(product.id)
                ),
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
        if run.mode is SearchMode.REPLACE:
            recs.sort(key=lambda rec: rec.rank)  # an offer of the agent can have several kinds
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
    ) -> "_Found":
        """The products of one category that pass every filter next to the kept routine."""
        items = self._repos.routine.for_user(user_id)
        products = products_of(self._repos, items)
        kept = [i for i in items if i.status in COUNTED and (not replaced or i.id != replaced.id)]
        kept_entries = [entry_of_item(i, products) for i in kept]
        taken = self._taken(items, products, replaced)
        candidates = self._repos.products.in_category(category)
        if not any(has_current_data(p, self._now) for p in candidates):
            return _Found(SearchStatus.FAILED, [], kept, products, 0)
        allowed = self._allowed(candidates, setup.constraints, taken)
        passed = [p for p in allowed if _goes_with(kept_entries, entry_of(p))]
        status = SearchStatus.DONE if passed else SearchStatus.NO_MATCH
        return _Found(status, passed, kept, products, len(allowed) - len(passed))

    def _beside(self, user_id: UUID, replaced: RoutineItem | None) -> str | None:
        """What the fixed rules can say about the products in use next to a suggested one."""
        items = self._repos.routine.for_user(user_id)
        products = products_of(self._repos, items)
        kept = [i for i in items if i.status in COUNTED and (not replaced or i.id != replaced.id)]
        known = [i for i in kept if entry_of_item(i, products).known]
        unknown = [i for i in kept if i not in known]
        parts = []
        if known:
            names = ", ".join(item_label(i, products) for i in known)
            parts.append(f"No clash found with {names}.")
        if unknown:
            names = ", ".join(item_label(i, products) for i in unknown)
            parts.append(f"Not fully compared with {names}: we do not have the full list.")
        return " ".join(parts) or None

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

    def _allowed(
        self, candidates: list[Product], constraints: Constraints, taken: set[str]
    ) -> list[Product]:
        """Not in the routine already, and through every hard filter."""
        return [
            p
            for p in candidates
            if not product_keys(p) & taken and rejection(p, constraints) is None
        ]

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
        needs: Needs,
        picks: Mapping[UUID, RankedPick],
        compatibility: str | None,
    ) -> Recommendation:
        fit: Fit = fit_of(product, needs)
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
            reason=ai_reason or code_reason(fit, has_avoid),
            reason_is_ai=ai_reason is not None,
            cautions=fixed_cautions(product, setup.exclusions, fit.less_suited),
            ai_caution=ai_caution,
            matches=fit.matches,
            compatibility=compatibility,
        )


def _goes_with(kept: list[RoutineEntry], entry: RoutineEntry) -> bool:
    """The same rules "choose" checks, also for an empty routine: never offer a product that
    cannot be chosen (a drying cleanser alone breaks R-BAL-01)."""
    return not added_findings(kept, entry) and not breaks_unknown_rule(kept, entry)


def _joined(*parts: str | None) -> str | None:
    return " ".join(part for part in parts if part) or None


def _failure(status: SearchStatus) -> str | None:
    if status is SearchStatus.FAILED:
        return UNAVAILABLE
    if status is SearchStatus.NO_MATCH:
        return NO_MATCH
    return None
