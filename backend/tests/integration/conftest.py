from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import create_app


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
