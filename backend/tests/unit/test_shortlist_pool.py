"""Which products the AI is shown. With a real catalogue the cheapest 8 are often one brand."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.adapters.fake_llm import FakeLlm
from app.domain.concern_fit import Needs, Wanted
from app.domain.product import Product
from app.domain.routine_rules import Category
from app.reference.concern_knowledge import Need
from app.services.ai_service import AiService
from app.services.ports import ShortlistAnswer, ShortlistRequest
from app.services.shortlist_steps import MAX_CANDIDATES, pool_for_ai, shortlist_many

NOW = datetime(2026, 12, 24, tzinfo=UTC)
NEEDS = Needs((Wanted(Need.DRYNESS, 8),), frozenset())


def product(brand: str, price: int) -> Product:
    return Product(
        uuid4(), "", f"{brand} {price}", brand, Category.CLEANSER, price, True, ("Water",), NOW, NOW
    )


def test_the_ai_sees_one_product_of_each_brand_before_a_second_of_the_same() -> None:
    cheap = [product("Cheap", 100 + n) for n in range(10)]
    others = [product(f"Brand {n}", 500 + n) for n in range(3)]
    pool = pool_for_ai([*cheap, *others])
    assert len(pool) == MAX_CANDIDATES
    assert pool == [cheap[0], *others, *cheap[1:5]]


def test_a_short_list_is_shown_whole() -> None:
    few = [product("Cheap", 100), product("Cheap", 101), product("Other", 300)]
    assert set(p.id for p in pool_for_ai(few)) == {p.id for p in few}


class Recorder(FakeLlm):
    def __init__(self) -> None:
        self.sent: list[ShortlistRequest] = []

    def shortlist(self, request: ShortlistRequest) -> ShortlistAnswer:
        self.sent.append(request)
        return super().shortlist(request)


class NoCalls:
    def add(self, user_id: UUID | None, job: str, outcome: str, now: datetime) -> None: ...
    def counts_since(self, since: datetime, user_id: UUID | None = None) -> dict[str, int]:
        return {}


def test_a_whole_routine_sends_less_so_it_fits_the_free_limit() -> None:
    pools = {c: [product(f"{c} {n}", 100 + n) for n in range(10)] for c in ("A", "B")}
    llm = Recorder()
    ai = AiService(NoCalls(), llm, 90, NOW)
    results = shortlist_many(ai, uuid4(), {}, NEEDS, pools)
    assert [len(request.candidates) for request in llm.sent] == [4, 4]
    assert all(len(results[c].ordered) == 10 for c in pools)  # nothing is lost from the list


def test_a_brand_with_a_curly_apostrophe_is_not_written_twice() -> None:
    item = replace(product("I'm From", 850), name="I\u2019m From Rice Sunscreen")
    assert item.display_name == "I\u2019m From Rice Sunscreen"
