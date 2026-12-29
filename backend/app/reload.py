"""Keeps the shop products fresh: `python -m app.reload`, a container of its own (feature 31).

Once an hour it looks at the age of the saved products and reads the shop again when most of them
are a day old. A fixed time at night would be missed while the computer is off. With the sample
products there is nothing to do: it only waits.
"""

import logging
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine

from app.adapters.db.product_repository import SqlProductRepository
from app.adapters.db.shop_lock import whole_shop
from app.config import load_settings
from app.db import create_db_engine
from app.seed import read_shop, save
from app.services.catalogue_service import FetchedProduct

RELOAD_AFTER = timedelta(hours=24)
LOOK_EVERY_SECONDS = 3600
logger = logging.getLogger("skinwise")


def is_due(dates: Sequence[datetime | None], now: datetime) -> bool:
    """More than half are old. Not all: a product the shop no longer has keeps its old date for
    ever. And a reload that stopped halfway has to be tried again."""
    fresh = sum(date is not None and now - date < RELOAD_AFTER for date in dates)
    return fresh == 0 or fresh * 2 < len(dates)


def one_round(engine: Engine, read: Callable[[], list[FetchedProduct]], now: datetime) -> None:
    """Reads the shop if it is time. Whatever fails, the saved products stay and the next round
    tries again."""
    try:
        with engine.connect() as connection:
            dates = SqlProductRepository(connection).shop_price_dates()
        if not is_due(dates, now):
            return
        logger.info("reload: reading the shop, this takes some minutes")
        with whole_shop(engine):
            products = read()
        if not products:
            logger.warning("reload: the shop gave no products, the saved ones stay")
            return
        save(engine, products, now, real=True)
        logger.info("reload: done (products=%d)", len(products))
    except Exception as error:  # this container must live on; the text could hold anything
        logger.error("reload: failed (%s), trying again later", type(error).__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()
    engine = create_db_engine(settings.database_url)
    real = settings.product_source == "skinnora"
    logger.info("reload: %s", "on" if real else "off, the sample products need none")
    while True:
        if real:
            one_round(engine, lambda: read_shop(settings), datetime.now(UTC))
        time.sleep(LOOK_EVERY_SECONDS)


if __name__ == "__main__":
    main()
