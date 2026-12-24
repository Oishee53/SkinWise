import logging
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.config import load_settings
from app.main import create_app

# Port 1 refuses the connection at once.
UNREACHABLE = "postgresql+psycopg://skinwise:s3cret-pw@127.0.0.1:1/skinwise_test"


class Probe(BaseModel):
    password: int


def client_without_database() -> TestClient:
    return TestClient(create_app(load_settings({"DATABASE_URL": UNREACHABLE})))


def newest_migration() -> str:
    ini = Path(__file__).resolve().parents[2] / "alembic.ini"
    head = ScriptDirectory.from_config(Config(str(ini))).get_current_head()
    assert head is not None
    return head


def test_health_is_503_without_database_and_hides_the_connection_string() -> None:
    response = client_without_database().get("/api/health")

    assert response.status_code == 503
    assert response.json()["code"] == "database_unavailable"
    for secret in ("s3cret-pw", "postgresql", "127.0.0.1"):
        assert secret not in response.text


@pytest.mark.parametrize(
    ("method", "path", "status"),
    [("GET", "/api/nothing", 404), ("POST", "/api/health", 405)],
)
def test_errors_have_code_message_and_next_action(method: str, path: str, status: int) -> None:
    response = client_without_database().request(method, path)

    assert response.status_code == status
    assert set(response.json()) == {"code", "message", "next_action"}
    assert all(response.json().values())


def test_invalid_input_has_the_same_error_shape_and_does_not_echo_the_input() -> None:
    app = create_app(load_settings({"DATABASE_URL": UNREACHABLE}))

    def probe(body: Probe) -> None:
        return None

    app.add_api_route("/api/probe", probe, methods=["POST"])

    response = TestClient(app).post("/api/probe", json={"password": "hunter2-secret"})

    assert response.status_code == 422
    assert set(response.json()) == {"code", "message", "next_action"}
    assert all(response.json().values())
    for private in ("hunter2-secret", "password"):
        assert private not in response.text


def test_unexpected_error_has_the_same_shape_and_nothing_private_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = create_app(load_settings({"DATABASE_URL": UNREACHABLE}))

    def broken() -> None:
        raise RuntimeError("private detail")

    app.add_api_route("/api/broken", broken)

    # The default client re-raises anything the server re-raises, so this also fails if the
    # error escapes to the server, which would log its full text.
    with caplog.at_level(logging.INFO):
        response = TestClient(app).get("/api/broken")

    assert response.status_code == 500
    assert set(response.json()) == {"code", "message", "next_action"}
    assert "private detail" not in response.text
    assert "private detail" not in caplog.text
    assert all(record.exc_info is None for record in caplog.records)
    assert "RuntimeError" in caplog.text


def test_health_is_200_with_the_schema_version() -> None:
    response = TestClient(create_app()).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "schema_version": newest_migration(),
        "llm_provider": "fake",
        "product_source": "fake",
        "test_tools": True,
        "agent": True,
    }


def test_health_says_there_is_no_agent_for_an_ai_without_tools() -> None:
    app = create_app()
    app.state.llm = object()  # Claude here: it has no next_step
    assert TestClient(app).get("/api/health").json()["agent"] is False
