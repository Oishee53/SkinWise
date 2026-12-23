from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.adapters.db.product_repository import SqlProductRepository
from app.adapters.fake_llm import FakeLlm
from app.main import create_app
from app.services.catalogue_service import sample_products, store


@pytest.fixture
def app() -> Iterator[FastAPI]:
    """The real app on the test database, with every account removed first."""
    application = create_app()
    with application.state.engine.begin() as connection:
        connection.execute(text("TRUNCATE users CASCADE"))
    yield application
    application.state.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture
def catalogue(app: FastAPI) -> None:
    """The labelled sample catalogue, freshly dated (upsert: safe to run for every test)."""
    with app.state.engine.begin() as connection:
        store(sample_products(), SqlProductRepository(connection), datetime.now(UTC))


@pytest.fixture(autouse=True)
def ai_up() -> Iterator[None]:
    FakeLlm.set_down(False)
    yield
    FakeLlm.set_down(False)
