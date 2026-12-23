"""Choose a recommendation (slice 4c), start a from-scratch plan (slice 5b), and exclude.

Before anything is saved the server checks again, with the same filter functions as the search:
the gate (in the API), an unexpired search of this user, the hard filters and the routine rules.
"""

from datetime import datetime
from uuid import UUID, uuid4

from app.domain.product import Product
from app.domain.product_filters import REJECTION_TEXT, Constraints, rejection
from app.domain.records import (
    ExclusionReason,
    Recommendation,
    RoutineItem,
    SearchMode,
    SearchRun,
)
from app.domain.routine_composer import entry_of, routine_problems
from app.domain.routine_item_rules import ItemSource, RoutineStatus
from app.domain.routine_rules import added_findings, breaks_unknown_rule
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import StoredAssessment
from app.services.ports import Repos, SecondPatchTest
from app.services.refusal import Refused, not_found
from app.services.routine_context import (
    COUNTED,
    constraints_for,
    entry_of_item,
    exclusions_of,
    products_of,
)
from app.services.search_service import SearchService


def refused(code: str, message: str, next_action: str = "Search again.") -> Refused:
    return Refused(409, code, message, next_action)


class ChooseService:
    def __init__(self, repos: Repos, searches: SearchService, now: datetime) -> None:
        self._repos = repos
        self._searches = searches
        self._now = now

    def choose(self, user_id: UUID, assessment: StoredAssessment, rec_id: UUID) -> RoutineItem:
        self._repos.routine.lock_user(user_id)
        rec, run = self._rec_and_run(user_id, rec_id)
        if run.mode is not SearchMode.REPLACE:
            raise refused("use_start_plan", "Start the whole routine instead.", "Press Start.")
        product = self._product(rec)
        items = self._repos.routine.for_user(user_id)
        replaced = next((i for i in items if i.id == run.replaces_item_id), None)
        self.check_one_at_a_time(user_id, items, replaced)
        self._recheck(user_id, assessment, product, items, replaced)
        item = RoutineItem(
            id=uuid4(),
            user_id=user_id,
            source=ItemSource.APP,
            category=product.category,
            time_of_day=entry_of(product).time_of_day,
            product_id=product.id,
            typed_name=None,
            ingredient_names=product.ingredients or (),
            ingredients_readable=True,
            status=RoutineStatus.PATCH_TESTING,
            created_at=self._now,
            replaces_item_id=replaced.id if replaced else None,
            plan_id=replaced.plan_id if replaced else None,
            plan_order=replaced.plan_order if replaced else None,
            patch_started_at=self._now,
        )
        self._add(item)
        return item

    def start_plan(
        self, user_id: UUID, assessment: StoredAssessment, run_id: UUID
    ) -> list[RoutineItem]:
        self._repos.routine.lock_user(user_id)
        run = self._repos.searches.get(user_id, run_id)
        if run is None:
            raise not_found("That search")
        if run.mode is not SearchMode.SCRATCH:
            raise refused("not_a_plan", "This result is not a whole routine.")
        self._not_expired(user_id, run)
        recs = [r for r in self._repos.searches.recommendations(run.id) if r.in_plan]
        if not recs:
            raise refused("empty_plan", "This routine has no products to start.")
        items = self._repos.routine.for_user(user_id)
        self.check_one_at_a_time(user_id, items, None)
        products = [self._product(rec) for rec in recs]
        constraints = self._constraints(user_id, assessment)
        for product in products:
            reason = rejection(product, constraints)
            if reason is not None:
                raise refused(
                    "product_no_longer_passes",
                    f"{product.display_name}: {REJECTION_TEXT[reason]}",
                )
        broken = routine_problems(products)
        if broken:
            message = " ".join(REGISTERED[rule_id].message for rule_id in broken)
            raise refused("routine_rule_broken", f"The routine no longer fits together. {message}")
        plan_id = uuid4()
        created = []
        for order, (rec, product) in enumerate(zip(recs, products, strict=True)):
            first = order == 0
            item = RoutineItem(
                id=uuid4(),
                user_id=user_id,
                source=ItemSource.APP,
                category=product.category,
                time_of_day=rec.time_of_day or entry_of(product).time_of_day,
                product_id=product.id,
                typed_name=None,
                ingredient_names=product.ingredients or (),
                ingredients_readable=True,
                status=RoutineStatus.PATCH_TESTING if first else RoutineStatus.PLANNED,
                created_at=self._now,
                plan_id=plan_id,
                plan_order=order,
                patch_started_at=self._now if first else None,
            )
            self._add(item)
            created.append(item)
        return created

    def exclude(self, user_id: UUID, product_id: UUID) -> None:
        if self._repos.products.get(product_id) is None:
            raise not_found("That product")
        self._repos.history.add_exclusion(
            user_id, product_id, None, ExclusionReason.USER_CHOSE, self._now
        )

    def check_one_at_a_time(
        self, user_id: UUID, items: list[RoutineItem], replaced: RoutineItem | None
    ) -> None:
        """R-ONE-01: no new choice while a test runs, a started product waits for its first
        check-in, or a plan is unfinished. Replacing that same product is allowed."""
        for item in items:
            if replaced is not None and item.id == replaced.id:
                continue
            if item.status is RoutineStatus.PATCH_TESTING:
                raise refused(
                    "patch_test_running",
                    "Finish that patch test first. One new product at a time (R-ONE-01).",
                    "Open your routine.",
                )
            if item.status is RoutineStatus.PLANNED and not (
                replaced is not None and replaced.plan_id == item.plan_id
            ):
                raise refused(
                    "plan_unfinished",
                    "Your routine plan is not finished yet. Start its next product instead.",
                    "Open your routine.",
                )
            if item.source is ItemSource.APP and item.status is RoutineStatus.IN_USE:
                first = self._repos.checkins.for_item(item.id)
                if first and first[0].answer is None:
                    due = first[0].due_at.date().isoformat()
                    raise refused(
                        "checkin_first",
                        f"Answer the first check-in of your newest product first (due {due}).",
                        "Open your routine.",
                    )

    def _rec_and_run(self, user_id: UUID, rec_id: UUID) -> tuple[Recommendation, SearchRun]:
        rec = self._repos.searches.recommendation(user_id, rec_id)
        run = self._repos.searches.get(user_id, rec.search_run_id) if rec else None
        if rec is None or run is None:
            raise not_found("That result")
        self._not_expired(user_id, run)
        return rec, run

    def _not_expired(self, user_id: UUID, run: SearchRun) -> None:
        if self._searches.is_expired(user_id, run):
            raise refused(
                "search_expired",
                "This result is out of date because your answers or profile changed.",
            )

    def _product(self, rec: Recommendation) -> Product:
        product = self._repos.products.get(rec.product_id)
        if product is None:
            raise refused("product_gone", "This product is no longer in our catalogue.")
        return product

    def _constraints(self, user_id: UUID, assessment: StoredAssessment) -> Constraints:
        stored = self._repos.profiles.get(user_id)
        if stored is None:
            raise Refused(409, "profile_required", "Please fill in your profile first.", "")
        avoid = tuple(e.text for e in stored.profile.avoid_list)
        return constraints_for(
            self._repos,
            user_id,
            exclusions_of(assessment),
            avoid,
            stored.profile.budget_bdt,
            self._now,
        )

    def _recheck(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        product: Product,
        items: list[RoutineItem],
        replaced: RoutineItem | None,
    ) -> None:
        reason = rejection(product, self._constraints(user_id, assessment))
        if reason is not None:
            raise refused("product_no_longer_passes", REJECTION_TEXT[reason])
        kept = [i for i in items if i.status in COUNTED and (not replaced or i.id != replaced.id)]
        products = products_of(self._repos, kept)
        kept_entries = [entry_of_item(i, products) for i in kept]
        entry = entry_of(product)
        added = added_findings(kept_entries, entry)
        if added:
            message = " ".join(REGISTERED[rule_id].message for rule_id in added)
            raise refused("routine_rule_broken", message)
        if breaks_unknown_rule(kept_entries, entry):
            raise refused("unknown_product_kept", REGISTERED["R-UNK-01"].message)

    def _add(self, item: RoutineItem) -> None:
        try:
            self._repos.routine.add(item)
        except SecondPatchTest:
            raise refused(
                "patch_test_running",
                "Finish that patch test first. One new product at a time (R-ONE-01).",
                "Open your routine.",
            ) from None
