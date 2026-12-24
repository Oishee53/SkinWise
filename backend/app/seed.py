"""Load the catalogue: `python -m app.seed`.

PRODUCT_SOURCE=fake loads the labelled sample catalogue; PRODUCT_SOURCE=skinnora runs the
polite fetcher against the real shop (owner only, never in tests).
"""

import logging
import sys
from collections import Counter
from datetime import UTC, datetime

from app.adapters.db.product_repository import SqlProductRepository
from app.config import load_settings
from app.db import create_db_engine
from app.services.catalogue_service import FetchedProduct, readable_names, sample_products, store


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = load_settings()
    real = settings.product_source == "skinnora"
    products: list[FetchedProduct]
    if real:
        from app.adapters.skinnora import SkinnoraFetcher

        fetcher = SkinnoraFetcher(settings.scrape_user_agent, settings.scrape_min_interval_seconds)
        products = list(fetcher.products())
        print(f"Skipped pages: {dict(fetcher.skipped)}")
        if not products:
            sys.exit("No products could be read from the shop. The stored catalogue is unchanged.")
    else:
        products = sample_products()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as connection:
        repository = SqlProductRepository(connection)
        count = store(products, repository, datetime.now(UTC))
        if real:
            repository.retire_samples()
    print(f"Stored {count} products from {settings.product_source}.")
    for category, total in Counter(p.category.value for p in products).items():
        readable = sum(
            p.category.value == category and readable_names(p.ingredient_text) is not None
            for p in products
        )
        print(f"  {category}: {total}, of which {readable} have a readable ingredient list")


if __name__ == "__main__":
    main()
