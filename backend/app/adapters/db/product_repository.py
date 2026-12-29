from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Connection, Row, delete, select, update
from sqlalchemy.dialects.postgresql import insert

from app.adapters.db.tables import products as table
from app.adapters.db.tables import reaction_reports, routine_items
from app.domain.product import Product
from app.domain.product_search import match_words
from app.domain.routine_rules import Category

MAX_SEARCH_RESULTS = 10
_IS_SAMPLE = table.c.source_url.like("sample://%")


def _to_product(row: Row[Any]) -> Product:
    return Product(
        id=row.id,
        source_url=row.source_url,
        name=row.name,
        brand=row.brand,
        category=Category(row.category),
        price_bdt=row.price_bdt,
        in_stock=row.in_stock,
        ingredients=tuple(row.ingredients) if row.ingredients is not None else None,
        price_fetched_at=row.price_fetched_at,
        ingredients_fetched_at=row.ingredients_fetched_at,
    )


def _escape_like(text: str) -> str:
    """`%` and `_` are matched as letters, not as wildcards."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class SqlProductRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def get(self, product_id: UUID) -> Product | None:
        row = self._connection.execute(select(table).where(table.c.id == product_id)).first()
        return _to_product(row) if row else None

    def get_many(self, product_ids: Sequence[UUID]) -> dict[UUID, Product]:
        if not product_ids:
            return {}
        rows = self._connection.execute(select(table).where(table.c.id.in_(list(product_ids))))
        return {row.id: _to_product(row) for row in rows}

    def get_by_url(self, url: str) -> Product | None:
        row = self._connection.execute(select(table).where(table.c.source_url == url)).first()
        return _to_product(row) if row else None

    def in_category(self, category: Category) -> list[Product]:
        rows = self._connection.execute(select(table).where(table.c.category == category.value))
        return [_to_product(row) for row in rows]

    def search_by_name(self, query: str) -> list[Product]:
        """The exact words first; if nothing has them, the same words in any order."""
        pattern = f"%{_escape_like(query)}%"
        statement = (
            select(table)
            .where(
                (table.c.name.ilike(pattern, escape="\\"))
                | table.c.brand.ilike(pattern, escape="\\")
            )
            .order_by(table.c.name)
            .limit(MAX_SEARCH_RESULTS)
        )
        if exact := [_to_product(row) for row in self._connection.execute(statement)]:
            return exact
        # A few hundred products: comparing them here is simpler than a search index.
        everything = [_to_product(row) for row in self._connection.execute(select(table))]
        return match_words(query, everything)[:MAX_SEARCH_RESULTS]

    def has_samples(self) -> bool:
        """Sample products a search could still offer."""
        query = select(table.c.id).where(_IS_SAMPLE, table.c.in_stock.is_(True)).limit(1)
        return self._connection.execute(query).first() is not None

    def shop_price_dates(self) -> list[datetime | None]:
        """When each shop product was last read. The samples have no shop."""
        query = select(table.c.price_fetched_at).where(~_IS_SAMPLE)
        return list(self._connection.execute(query).scalars())

    def retire_samples(self) -> None:
        """Once real products are loaded: samples go, and one still in somebody's routine or
        reaction report is kept but marked out of stock, so it is never offered."""
        used = select(routine_items.c.product_id).where(routine_items.c.product_id.is_not(None))
        reported = select(reaction_reports.c.product_id).where(
            reaction_reports.c.product_id.is_not(None)
        )
        self._connection.execute(
            delete(table).where(_IS_SAMPLE, table.c.id.not_in(used), table.c.id.not_in(reported))
        )
        self._connection.execute(update(table).where(_IS_SAMPLE).values(in_stock=False))

    def mark_gone(self, url: str, now: datetime) -> None:
        """The shop has no such page now. A later reload brings the product back if it returns."""
        values = {"in_stock": False, "price_fetched_at": now, "updated_at": now}
        self._connection.execute(update(table).where(table.c.source_url == url).values(values))

    def all_urls(self) -> list[str]:
        return [str(url) for url in self._connection.execute(select(table.c.source_url)).scalars()]

    def upsert(
        self,
        *,
        source_url: str,
        name: str,
        brand: str,
        category: Category,
        price_bdt: int | None,
        in_stock: bool | None,
        ingredient_text: str | None,
        ingredients: Sequence[str] | None,
        fetched_at: datetime,
    ) -> None:
        """Stores a fresh fetch. A vanished or unreadable list clears the stored one."""
        values: dict[str, Any] = {
            "name": name,
            "brand": brand,
            "category": category.value,
            "price_bdt": price_bdt,
            "in_stock": in_stock,
            "ingredient_text": ingredient_text,
            "ingredients": list(ingredients) if ingredients is not None else None,
            "price_fetched_at": fetched_at,
            "ingredients_fetched_at": fetched_at if ingredients is not None else None,
            "updated_at": fetched_at,
        }
        statement = insert(table).values(id=uuid4(), source_url=source_url, **values)
        statement = statement.on_conflict_do_update(index_elements=["source_url"], set_=values)
        self._connection.execute(statement)
