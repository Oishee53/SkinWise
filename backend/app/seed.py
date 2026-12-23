"""Load the catalogue: `python -m app.seed`.

PRODUCT_SOURCE=fake loads the labelled sample catalogue; PRODUCT_SOURCE=skinnora runs the
polite fetcher against the real shop (owner only, never in tests).
"""

import logging
from datetime import UTC, datetime

from app.adapters.db.product_repository import SqlProductRepository
from app.config import load_settings
from app.db import create_db_engine
from app.services.catalogue_service import FetchedProduct, sample_products, store


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = load_settings()
    products: list[FetchedProduct]
    if settings.product_source == "skinnora":
        from app.adapters.skinnora import SkinnoraFetcher

        fetcher = SkinnoraFetcher(settings.scrape_user_agent, settings.scrape_min_interval_seconds)
        products = list(fetcher.products())
    else:
        products = sample_products()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as connection:
        count = store(products, SqlProductRepository(connection), datetime.now(UTC))
    print(f"Stored {count} products from {settings.product_source}.")


if __name__ == "__main__":
    main()
