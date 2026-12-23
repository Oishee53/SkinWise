"""Patch test, start using, stop (slice 6a) and starting the next product of a plan (slice 5b)."""

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from app.domain.product import Product, ingredients_are_current, price_is_current
from app.domain.product_filters import REJECTION_TEXT, rejection
from app.domain.records import ExclusionReason, RoutineItem
from app.domain.routine_composer import entry_of
from app.domain.routine_item_rules import (
    PlanStep,
    RoutineStatus,
    checkin_offsets,
    patch_day,
    patch_test_done,
    step_unlocked,
)
from app.domain.routine_rules import Category, added_findings, raw_findings
from app.domain.rule_registry import REGISTERED
from app.domain.safety_outcome import StoredAssessment
from app.services.ports import Repos
from app.services.refusal import Refused, not_found
from app.services.routine_context import (
    constraints_for,
    entry_of_item,
    exclusions_of,
    item_label,
    products_of,
    typed_key,
)

PRESCRIBED = "If it was prescribed, ask your doctor first."


def _refused(code: str, message: str, next_action: str = "Open your routine.") -> Refused:
    return Refused(409, code, message, next_action)


class RoutineItemService:
    def __init__(self, repos: Repos, now: datetime) -> None:
        self._repos = repos
        self._now = now

    def _item(self, user_id: UUID, item_id: UUID) -> RoutineItem:
        item = self._repos.routine.get(user_id, item_id)
        if item is None:
            raise not_found("That product")
        return item

    def _product(self, item: RoutineItem) -> Product:
        product = self._repos.products.get(item.product_id) if item.product_id else None
        if product is None:
            raise _refused("product_gone", "This product is no longer in our catalogue.")
        return product

    def start_using(
        self, user_id: UUID, assessment: StoredAssessment, item_id: UUID
    ) -> RoutineItem:
        self._repos.routine.lock_user(user_id)
        item = self._item(user_id, item_id)
        if item.status is not RoutineStatus.PATCH_TESTING or item.patch_started_at is None:
            raise _refused("not_patch_testing", "Only a product being patch tested can start.")
        if not patch_test_done(item.patch_started_at, self._now):
            day = patch_day(item.patch_started_at, self._now)
            raise _refused(
                "patch_test_not_done",
                f"This is day {day} of the patch test. You can start from day 8, after 7 full "
                "days with no reaction.",
            )
        product = self._product(item)
        self._safety_recheck(user_id, assessment, product, check_stock_and_budget=False)
        self._clash_recheck(user_id, item, product)
        started = replace(item, status=RoutineStatus.IN_USE, in_use_since=self._now)
        self._repos.routine.save(started)
        if item.replaces_item_id:
            old = self._repos.routine.get(user_id, item.replaces_item_id)
            if old is not None and old.status is not RoutineStatus.STOPPED:
                self._repos.routine.stop(old, self._now)  # no exclusion (slice 6a)
        stored = self._repos.profiles.get(user_id)
        if stored is not None:
            for sequence, offset in enumerate(
                checkin_offsets(item.category, stored.profile.top_goal), start=1
            ):
                self._repos.checkins.add(user_id, item.id, sequence, self._now + offset)
        return started

    def stop(self, user_id: UUID, item_id: UUID, did_not_suit: bool) -> RoutineItem:
        """Always allowed. "It did not suit me" also excludes the product (reason: stopped)."""
        item = self._item(user_id, item_id)
        if item.status is RoutineStatus.STOPPED:
            return item
        stopped = self._repos.routine.stop(item, self._now)
        if did_not_suit:
            self._repos.history.add_exclusion(
                user_id,
                item.product_id,
                None if item.product_id else typed_key(item.typed_name),
                ExclusionReason.STOPPED,
                self._now,
            )
        return stopped

    def start_next(self, user_id: UUID, assessment: StoredAssessment, plan_id: UUID) -> RoutineItem:
        self._repos.routine.lock_user(user_id)
        items = [i for i in self._repos.routine.for_user(user_id) if i.plan_id == plan_id]
        planned = sorted(
            (i for i in items if i.status is RoutineStatus.PLANNED),
            key=lambda i: i.plan_order or 0,
        )
        if not items or not planned:
            raise not_found("That plan step")
        step = planned[0]
        if not step_unlocked(self.plan_steps(items), step.plan_order or 0):
            raise _refused(
                "step_locked",
                "Answer the first check-in of the earlier products first (working well or no "
                "change yet), or stop them.",
            )
        everything = self._repos.routine.for_user(user_id)
        if any(i.status is RoutineStatus.PATCH_TESTING for i in everything):
            raise _refused("patch_test_running", "Finish the patch test that is running first.")
        product = self._product(step)
        if not (
            price_is_current(product, self._now) and ingredients_are_current(product, self._now)
        ):
            raise _refused(
                "product_data_old",
                "The information about this product is out of date.",
                "Try again after the catalogue is refreshed.",
            )
        self._safety_recheck(user_id, assessment, product, check_stock_and_budget=True)
        self._clash_recheck(user_id, step, product)
        started = replace(step, status=RoutineStatus.PATCH_TESTING, patch_started_at=self._now)
        self._repos.routine.save(started)
        return started

    def plan_steps(self, items: list[RoutineItem]) -> list[PlanStep]:
        steps = []
        for item in items:
            checkins = self._repos.checkins.for_item(item.id)
            first = checkins[0].answer if checkins else None
            steps.append(PlanStep(item.plan_order or 0, item.status, first))
        return steps

    def _safety_recheck(
        self,
        user_id: UUID,
        assessment: StoredAssessment,
        product: Product,
        check_stock_and_budget: bool,
    ) -> None:
        stored = self._repos.profiles.get(user_id)
        avoid = tuple(e.text for e in stored.profile.avoid_list) if stored else ()
        budget = stored.profile.budget_bdt if stored else 0
        constraints = constraints_for(
            self._repos, user_id, exclusions_of(assessment), avoid, budget, self._now
        )
        reason = rejection(product, constraints, check_stock_and_budget=check_stock_and_budget)
        if reason is not None:
            raise _refused(
                "do_not_continue",
                f"Do not continue with this product. {REJECTION_TEXT[reason]}",
                "Stop it and find another.",
            )

    def _clash_recheck(self, user_id: UUID, item: RoutineItem, product: Product) -> None:
        """Against products in use, without the one it replaces. In a plan, a moisturiser later
        in the same plan satisfies R-BAL-01 (doc 05)."""
        items = self._repos.routine.for_user(user_id)
        kept = [
            i
            for i in items
            if i.status is RoutineStatus.IN_USE and i.id not in (item.id, item.replaces_item_id)
        ]
        products = products_of(self._repos, kept)
        kept_entries = [entry_of_item(i, products) for i in kept]
        candidate = replace(entry_of(product), id=str(item.id), time_of_day=item.time_of_day)
        added = set(added_findings(kept_entries, candidate))
        later_moisturiser = any(
            i.plan_id == item.plan_id
            and i.plan_id
            and i.category is Category.MOISTURISER
            and i.status is RoutineStatus.PLANNED
            for i in items
        )
        if later_moisturiser:
            added.discard("R-BAL-01")
        if not added:
            return
        others = sorted(
            {
                item_label(k, products)
                for rule_id, ids in raw_findings([*kept_entries, candidate])
                if rule_id in added
                for k in kept
                if str(k.id) in ids
            }
        )
        messages = " ".join(REGISTERED[rule_id].message for rule_id in sorted(added))
        names = f" Stop using {', '.join(others)} first. {PRESCRIBED}" if others else ""
        raise _refused("routine_clash", f"{messages}{names}", "Stop the other product first.")
