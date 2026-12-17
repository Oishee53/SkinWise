import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.adapters.db.profile_repository import SqlProfileRepository

PASSWORD = "a-long-test-password"  # a test value, not a real password
ERROR_KEYS = {"code", "message", "next_action"}


def profile_body(**changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "skin_type": "oily",
        "acne_prone": "yes",
        "dehydrated": "no",
        "sensitive": "not_sure",
        "top_goal": "breakouts",
        "other_concerns": ["dark_marks"],
        "weather": "hot_humid",
        "air_conditioning": True,
        "avoid_list": ["Mystery Oil"],
        "budget_bdt": 1500,
    }
    return {**body, **changes}


def sign_up(app: FastAPI, email: str = "ana@example.com") -> TestClient:
    client = TestClient(app)
    response = client.post(
        "/api/auth/register", json={"email": email, "password": PASSWORD, "age_band": "18-49"}
    )
    assert response.status_code == 201
    return client


def save(client: TestClient, body: dict[str, Any]) -> Response:
    return client.put("/api/profile", json=body)


def rows(app: FastAPI) -> int:
    with app.state.engine.connect() as connection:
        return int(connection.execute(text("SELECT count(*) FROM skin_profiles")).scalar_one())


def assert_invalid(response: Response, code: str = "invalid_profile") -> None:
    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS
    assert response.json()["code"] == code


def test_a_visitor_who_is_not_logged_in_cannot_read_or_save(app: FastAPI) -> None:
    visitor = TestClient(app)

    assert visitor.get("/api/profile").status_code == 401
    assert save(visitor, profile_body()).status_code == 401
    assert rows(app) == 0


# 4 ---------------------------------------------------------------------------------------


def test_reading_before_any_save_says_there_is_no_profile_yet(app: FastAPI) -> None:
    response = sign_up(app).get("/api/profile")

    assert response.status_code == 200
    body = response.json()
    assert body["profile"] is None
    assert body["version"] is None
    assert body["suggested_weather"] in {"hot_humid", "cool_dry"}
    assert "Fragrance" in body["common_allergens"]


# 1, 2, 3 ---------------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["top_goal", "weather", "budget_bdt"])
def test_a_missing_required_field_is_refused(app: FastAPI, field: str) -> None:
    body = profile_body()
    del body[field]

    response = save(sign_up(app), body)

    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS
    assert rows(app) == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"skin_type": "purple"},
        {"acne_prone": "maybe"},
        {"top_goal": "world peace"},
        {"weather": "stormy"},
        {"other_concerns": ["nonsense"]},
        {"budget_bdt": "1500"},
        {"budget_bdt": 12.5},
        {"budget_bdt": True},
        {"air_conditioning": "sometimes"},
    ],
)
def test_a_value_outside_the_allowed_set_is_refused(app: FastAPI, changes: dict[str, Any]) -> None:
    response = save(sign_up(app), profile_body(**changes))

    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS
    assert rows(app) == 0


@pytest.mark.parametrize("budget", [0, -5, 10**9])
def test_a_budget_that_makes_no_sense_is_refused_with_a_message(app: FastAPI, budget: int) -> None:
    assert_invalid(save(sign_up(app), profile_body(budget_bdt=budget)))
    assert rows(app) == 0


def test_too_many_concerns_are_refused(app: FastAPI) -> None:
    response = save(
        sign_up(app), profile_body(other_concerns=["dark_marks", "dryness", "oiliness"])
    )

    assert_invalid(response)


def test_too_many_or_too_long_avoid_entries_are_refused_and_not_repeated(app: FastAPI) -> None:
    client = sign_up(app)

    many = save(client, profile_body(avoid_list=[f"item {n}" for n in range(31)]))
    long = save(client, profile_body(avoid_list=["private-entry-" + "x" * 80]))

    assert_invalid(many)
    assert_invalid(long)
    assert "private-entry" not in long.text
    assert rows(app) == 0


def test_a_huge_request_is_refused_without_an_error_page(app: FastAPI) -> None:
    response = save(sign_up(app), profile_body(avoid_list=["x"] * 5000))

    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS


# saving and reading ----------------------------------------------------------------------


def test_a_saved_profile_is_read_back_with_version_1(app: FastAPI) -> None:
    client = sign_up(app)

    saved = save(client, profile_body())
    read = client.get("/api/profile")

    assert saved.status_code == 200
    assert saved.json()["version"] == 1
    assert read.json() == saved.json()
    profile = read.json()["profile"]
    assert profile["skin_type"] == "oily"
    assert profile["top_goal"] == "breakouts"
    assert profile["other_concerns"] == ["dark_marks"]
    assert profile["weather"] == "hot_humid"
    assert profile["air_conditioning"] is True
    assert profile["budget_bdt"] == 1500
    assert profile["avoid_list"] == [{"text": "Mystery Oil", "recognised": False}]


def test_the_optional_answers_may_be_left_out(app: FastAPI) -> None:
    body = {"top_goal": "dryness", "weather": "cool_dry", "budget_bdt": 900}

    response = save(sign_up(app), body)

    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["skin_type"] == "not_sure"
    assert profile["sensitive"] == "not_sure"
    assert profile["air_conditioning"] is None
    assert profile["other_concerns"] == []
    assert profile["avoid_list"] == []


# 6 ---------------------------------------------------------------------------------------


def test_the_version_rises_on_a_change_and_stays_when_nothing_changed(app: FastAPI) -> None:
    client = sign_up(app)

    first = save(client, profile_body()).json()["version"]
    same = save(client, profile_body()).json()["version"]
    changed = save(client, profile_body(budget_bdt=2000)).json()["version"]
    same_again = save(client, profile_body(budget_bdt=2000)).json()["version"]
    avoid_changed = save(client, profile_body(budget_bdt=2000, avoid_list=[])).json()["version"]

    assert [first, same, changed, same_again, avoid_changed] == [1, 1, 2, 2, 3]
    assert rows(app) == 1


def test_the_same_entry_with_other_capitals_is_merged_and_changes_nothing(app: FastAPI) -> None:
    client = sign_up(app)
    save(client, profile_body(avoid_list=["Mystery Oil"]))

    response = save(client, profile_body(avoid_list=["mystery oil", " MYSTERY  OIL"]))

    assert response.json()["version"] == 1
    assert [e["text"] for e in response.json()["profile"]["avoid_list"]] == ["Mystery Oil"]


def test_a_different_order_of_the_avoid_list_changes_nothing(app: FastAPI) -> None:
    client = sign_up(app)
    save(client, profile_body(avoid_list=["Lanolin", "Mystery Oil"]))

    response = save(client, profile_body(avoid_list=["mystery oil", "LANOLIN"]))

    assert response.json()["version"] == 1


def test_a_known_allergen_is_recognised(app: FastAPI) -> None:
    client = sign_up(app)
    names = client.get("/api/profile").json()["common_allergens"]

    response = save(client, profile_body(avoid_list=[names[0].lower(), "Mystery Oil"]))

    flags = {e["text"]: e["recognised"] for e in response.json()["profile"]["avoid_list"]}
    assert flags == {names[0].lower(): True, "Mystery Oil": False}


def test_parallel_first_saves_of_the_same_profile_make_one_row_at_version_1(
    app: FastAPI,
) -> None:
    client = sign_up(app)
    cookie = client.cookies.get("skinwise_session")

    def attempt(_: int) -> tuple[int, int | None]:
        other = TestClient(app)
        other.cookies.set("skinwise_session", cookie or "")
        response = save(other, profile_body())
        return response.status_code, response.json().get("version")

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = Counter(pool.map(attempt, range(10)))

    assert results == {(200, 1): 10}
    assert rows(app) == 1


def test_parallel_different_saves_never_fail_and_count_every_change(app: FastAPI) -> None:
    client = sign_up(app)
    cookie = client.cookies.get("skinwise_session")

    def attempt(budget: int) -> int:
        other = TestClient(app)
        other.cookies.set("skinwise_session", cookie or "")
        return save(other, profile_body(budget_bdt=budget)).status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = Counter(pool.map(attempt, range(100, 110)))

    assert statuses == {200: 10}
    assert client.get("/api/profile").json()["version"] == 10
    assert rows(app) == 1


# 5 ---------------------------------------------------------------------------------------


def test_two_users_each_read_and_change_only_their_own_profile(app: FastAPI) -> None:
    ana = sign_up(app, "ana@example.com")
    bo = sign_up(app, "bo@example.com")

    save(ana, profile_body(budget_bdt=1500))

    assert bo.get("/api/profile").json()["profile"] is None
    save(bo, profile_body(budget_bdt=700, top_goal="fine_lines", other_concerns=[]))
    assert ana.get("/api/profile").json()["profile"]["budget_bdt"] == 1500
    assert ana.get("/api/profile").json()["version"] == 1
    assert bo.get("/api/profile").json()["profile"]["budget_bdt"] == 700
    assert rows(app) == 2


# no private detail in the log ---------------------------------------------------------------


def test_a_database_error_leaves_no_profile_detail_in_the_log(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    client = sign_up(app)

    def failing(self: SqlProfileRepository, user_id: object) -> None:
        raise OperationalError(
            "SELECT skin_profiles",
            {"avoid": "zzqx-private-entry", "budget": 424242},
            Exception("x"),
        )

    monkeypatch.setattr(SqlProfileRepository, "get_for_update", failing)

    with caplog.at_level(logging.DEBUG):
        response = save(client, profile_body(avoid_list=["zzqx-private-entry"], budget_bdt=42424))

    assert response.status_code == 500
    assert "zzqx" not in caplog.text + response.text
    assert "42424" not in caplog.text + response.text
    assert all(record.exc_info is None for record in caplog.records)
