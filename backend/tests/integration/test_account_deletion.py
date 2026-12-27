"""Deleting an account removes everything that belongs to the user.

Later slices add tables with a `user_id` column. This test finds them in the database by itself,
so each new table is covered without editing this file.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.adapters.db.checkin_repository import SqlAiCallRepository

PASSWORD = "a-long-test-password"  # a test value, not a real password


ANSWERS = {
    "warning_signs": {
        sign: "no"
        for sign in (
            "face_swelling",
            "breathing",
            "eye_injury",
            "faint_with_swelling",
            "blistering_rash",
            "non_fading_rash",
            "hot_swollen_with_fever",
            "painful_swelling_or_fever",
            "fast_spreading_rash",
            "changed_mole",
            "deep_painful_spots",
            "acne_not_better",
        )
    },
    "health": {
        "pregnant": "no",
        "prescription": "no",
        "isotretinoin_now": "no",
        "isotretinoin_finished": "no",
        "procedure": "no",
        "conditions": {"selected": [], "skipped": False},
    },
}


PROFILE = {"top_goal": "dryness", "weather": "cool_dry", "budget_bdt": 900}


def sign_up(app: FastAPI, email: str) -> TestClient:
    """A new account that has also answered the safety questions and saved a profile."""
    client = TestClient(app)
    response = client.post(
        "/api/auth/register", json={"email": email, "password": PASSWORD, "age_band": "18-49"}
    )
    assert response.status_code == 201
    assert client.post("/api/safety/assessments", json=ANSWERS).status_code == 200
    assert client.put("/api/profile", json=PROFILE).status_code == 200
    return client


def user_id(app: FastAPI, email: str) -> UUID:
    with app.state.engine.connect() as connection:
        value = connection.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": email}
        ).scalar_one()
    assert isinstance(value, UUID)
    return value


def tables_owned_by_a_user(app: FastAPI) -> list[str]:
    with app.state.engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT table_name FROM information_schema.columns "
                "WHERE column_name = 'user_id' AND table_schema = 'public'"
            )
        )
        return [str(name) for name in rows.scalars()]


def rows_of(app: FastAPI, table: str, owner: UUID) -> int:
    with app.state.engine.connect() as connection:
        query = text(f"SELECT count(*) FROM {table} WHERE user_id = :owner")
        return int(connection.execute(query, {"owner": owner}).scalar_one())


def test_deleting_an_account_removes_the_user_and_leaves_another_user_untouched(
    app: FastAPI,
) -> None:
    leaving = sign_up(app, "leaving@example.com")
    staying = sign_up(app, "staying@example.com")
    leaving_id = user_id(app, "leaving@example.com")
    staying_id = user_id(app, "staying@example.com")
    owned = tables_owned_by_a_user(app)
    assert {"sessions", "safety_assessments", "skin_profiles"} <= set(owned)
    before = {table: rows_of(app, table, staying_id) for table in owned}
    assert before["safety_assessments"] == 1
    assert before["skin_profiles"] == 1
    assert rows_of(app, "skin_profiles", leaving_id) == 1
    assert rows_of(app, "safety_assessments", leaving_id) == 1

    response = leaving.delete("/api/me", headers={"Content-Type": "application/json"})

    assert response.status_code == 204
    header = response.headers["set-cookie"].lower()
    assert header.startswith("skinwise_session=") and "max-age=0" in header
    with app.state.engine.connect() as connection:
        left = connection.execute(
            text("SELECT count(*) FROM users WHERE id = :id"), {"id": leaving_id}
        ).scalar_one()
    assert left == 0
    for table in owned:
        assert rows_of(app, table, leaving_id) == 0, table
        assert rows_of(app, table, staying_id) == before[table], table
    assert staying.get("/api/me").status_code == 200


def test_after_deleting_an_account_the_old_cookie_and_the_old_login_no_longer_work(
    app: FastAPI,
) -> None:
    client = sign_up(app, "leaving@example.com")

    assert client.delete("/api/me", headers={"Content-Type": "application/json"}).status_code == 204

    assert client.get("/api/me").status_code == 401
    login = TestClient(app).post(
        "/api/auth/login", json={"email": "leaving@example.com", "password": PASSWORD}
    )
    assert login.status_code == 401


def test_deleting_an_account_without_logging_in_is_refused(app: FastAPI) -> None:
    sign_up(app, "staying@example.com")

    response = TestClient(app).delete("/api/me", headers={"Content-Type": "application/json"})

    assert response.status_code == 401
    assert rows_of(app, "sessions", user_id(app, "staying@example.com")) == 1


def test_the_ai_calls_of_a_deleted_account_still_count_but_belong_to_nobody(app: FastAPI) -> None:
    client = sign_up(app, "leaving@example.com")
    now = datetime.now(UTC)
    with app.state.engine.begin() as connection:
        calls = SqlAiCallRepository(connection)
        before = sum(calls.counts_since(now - timedelta(days=1)).values())
        calls.add(user_id(app, "leaving@example.com"), "agent", "ok", now)

    assert client.delete("/api/me", headers={"Content-Type": "application/json"}).status_code == 204

    with app.state.engine.begin() as connection:
        calls = SqlAiCallRepository(connection)
        assert sum(calls.counts_since(now - timedelta(days=1)).values()) == before + 1
        owners = connection.execute(
            text("SELECT user_id FROM ai_calls WHERE created_at = :now"), {"now": now}
        ).scalars()
        assert list(owners) == [None]
