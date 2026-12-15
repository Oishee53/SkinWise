import hashlib
import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.config import load_settings
from app.main import create_app

EMAIL = "ana@example.com"
PASSWORD = "a-long-test-password"  # a test value, not a real password
COOKIE = "skinwise_session"
UNREACHABLE = "postgresql+psycopg://skinwise:s3cret-pw@127.0.0.1:1/skinwise_test"


def register(
    client: TestClient, email: str = EMAIL, password: str = PASSWORD, band: str = "18-49"
) -> Response:
    return client.post(
        "/api/auth/register", json={"email": email, "password": password, "age_band": band}
    )


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    return client.post("/api/auth/login", json={"email": email, "password": password})


def count(app: FastAPI, table: str) -> int:
    with app.state.engine.connect() as connection:
        return int(connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())


def cookie_is_cleared(response: Response) -> bool:
    header = response.headers.get("set-cookie", "").lower()
    return header.startswith(f"{COOKIE}=") and "max-age=0" in header


def assert_error_shape(response: Response, status: int, code: str) -> None:
    assert response.status_code == status
    assert set(response.json()) == {"code", "message", "next_action"}
    assert response.json()["code"] == code
    assert all(response.json().values())


# 1
def test_under_18_is_turned_away(app: FastAPI, client: TestClient) -> None:
    response = register(client, band="under-18")

    assert_error_shape(response, 403, "under_18")
    assert "set-cookie" not in response.headers
    assert count(app, "users") == 0
    assert count(app, "sessions") == 0


def test_a_band_that_does_not_exist_is_refused(app: FastAPI, client: TestClient) -> None:
    response = register(client, band="teenager")

    assert response.status_code == 422
    assert count(app, "users") == 0


def test_a_password_shorter_than_10_characters_is_refused_with_a_message(
    app: FastAPI, client: TestClient
) -> None:
    response = register(client, password="123456789")

    assert_error_shape(response, 422, "weak_password")
    assert "10 to 200 characters" in response.json()["message"]
    assert count(app, "users") == 0


def test_a_password_over_200_characters_is_refused_with_the_same_message(
    app: FastAPI, client: TestClient
) -> None:
    response = register(client, password="x" * 201)

    assert_error_shape(response, 422, "weak_password")
    assert "10 to 200 characters" in response.json()["message"]
    assert count(app, "users") == 0


def test_an_email_over_254_characters_is_refused_with_a_message(client: TestClient) -> None:
    assert_error_shape(register(client, email="x" * 250 + "@example.com"), 422, "invalid_email")


@pytest.mark.parametrize("email", ["a\x00b@example.com", "ana@example.com​"])
def test_an_email_with_a_hidden_character_is_refused_not_a_server_error(
    app: FastAPI, client: TestClient, email: str
) -> None:
    assert_error_shape(register(client, email=email), 422, "invalid_email")
    assert count(app, "users") == 0


def test_login_with_a_hidden_character_in_the_email_is_a_normal_wrong_login(
    client: TestClient,
) -> None:
    response = login(client, email="a\x00b@example.com")

    assert_error_shape(response, 401, "invalid_credentials")


def test_a_look_alike_email_cannot_register_a_second_account(
    app: FastAPI, client: TestClient
) -> None:
    assert register(client).status_code == 201

    response = register(TestClient(app), email="ａna@example.com")

    assert_error_shape(response, 409, "email_taken")
    assert count(app, "users") == 1


def test_login_works_with_the_email_in_another_case_and_with_spaces(client: TestClient) -> None:
    register(client)

    response = login(TestClient(client.app), email="  ANA@Example.com ")

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_the_database_itself_refuses_an_under_18_user(app: FastAPI) -> None:
    insert = text(
        "INSERT INTO users (id, email, password_hash, age_band, created_at) "
        "VALUES (gen_random_uuid(), 'kid@example.com', 'x', 'under-18', now())"
    )

    with pytest.raises(IntegrityError), app.state.engine.begin() as connection:
        connection.execute(insert)

    assert count(app, "users") == 0


def test_parallel_wrong_passwords_cannot_get_past_the_lock(
    app: FastAPI, client: TestClient
) -> None:
    register(client)

    def wrong_guess(_: int) -> int:
        return login(TestClient(app), password="not-the-password").status_code

    with ThreadPoolExecutor(max_workers=20) as pool:
        answers = Counter(pool.map(wrong_guess, range(40)))

    assert answers == {401: 5, 429: 35}
    assert login(TestClient(app)).status_code == 429


def test_an_email_that_is_not_an_address_is_refused_with_a_message(client: TestClient) -> None:
    assert_error_shape(register(client, email="not-an-address"), 422, "invalid_email")


# 4
def test_an_email_already_used_is_refused_with_a_message(app: FastAPI, client: TestClient) -> None:
    assert register(client).status_code == 201

    response = register(TestClient(app), email="ANA@example.com")

    assert_error_shape(response, 409, "email_taken")
    assert count(app, "users") == 1


# 5
def test_every_state_changing_route_refuses_a_form_post(app: FastAPI, client: TestClient) -> None:
    paths = [
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
        if method.upper() in {"POST", "PUT", "PATCH", "DELETE"}
    ]
    assert ("POST", "/api/auth/register") in paths
    assert ("DELETE", "/api/me") in paths

    for method, path in paths:
        response = client.request(
            method,
            path,
            content="email=ana%40example.com&password=x",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert_error_shape(response, 415, "json_required")


def test_a_json_post_from_another_origin_is_refused(app: FastAPI, client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": EMAIL, "password": PASSWORD, "age_band": "18-49"},
        headers={"Origin": "http://evil.example"},
    )

    assert_error_shape(response, 403, "wrong_origin")
    assert count(app, "users") == 0


def test_a_json_post_from_the_same_origin_is_allowed(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": EMAIL, "password": PASSWORD, "age_band": "18-49"},
        headers={"Origin": "http://testserver"},
    )

    assert response.status_code == 201


# 6
def test_wrong_password_and_unknown_email_give_the_same_answer(client: TestClient) -> None:
    register(client)

    wrong = login(TestClient(client.app), password="not-the-password")
    unknown = login(TestClient(client.app), email="nobody@example.com")

    assert_error_shape(wrong, 401, "invalid_credentials")
    assert wrong.status_code == unknown.status_code
    assert wrong.json() == unknown.json()
    assert "set-cookie" not in wrong.headers


def test_the_sixth_attempt_is_refused_even_with_the_right_password(client: TestClient) -> None:
    register(client)
    other = TestClient(client.app)
    for _ in range(5):
        assert login(other, password="not-the-password").status_code == 401

    response = login(other)

    assert_error_shape(response, 429, "too_many_attempts")
    assert "set-cookie" not in response.headers


# 8
def test_a_tampered_cookie_gives_401(client: TestClient) -> None:
    register(client)

    client.cookies.clear()
    client.cookies.set(COOKIE, "tampered")

    assert_error_shape(client.get("/api/me"), 401, "not_logged_in")


def test_an_expired_session_gives_401(app: FastAPI, client: TestClient) -> None:
    register(client)
    with app.state.engine.begin() as connection:
        connection.execute(text("UPDATE sessions SET expires_at = now() - interval '1 minute'"))

    assert_error_shape(client.get("/api/me"), 401, "not_logged_in")


def test_logout_makes_the_old_cookie_useless(app: FastAPI, client: TestClient) -> None:
    register(client)
    old_token = client.cookies[COOKIE]

    response = client.post("/api/auth/logout", json={})

    assert response.status_code == 204
    assert cookie_is_cleared(response)
    assert count(app, "sessions") == 0
    client.cookies.set(COOKIE, old_token)
    assert_error_shape(client.get("/api/me"), 401, "not_logged_in")


def test_logout_without_a_session_is_not_an_error(client: TestClient) -> None:
    response = client.post("/api/auth/logout", json={})

    assert response.status_code == 204
    assert cookie_is_cleared(response)


# 9
def test_me_without_a_cookie_gives_401(client: TestClient) -> None:
    assert_error_shape(client.get("/api/me"), 401, "not_logged_in")


def test_me_shows_the_email_and_age_band_and_nothing_secret(client: TestClient) -> None:
    register(client, band="50+")

    response = client.get("/api/me")

    assert response.status_code == 200
    assert response.json() == {"email": EMAIL, "age_band": "50+"}


def test_login_starts_a_session(client: TestClient) -> None:
    register(client)
    fresh = TestClient(client.app)

    response = login(fresh)

    assert response.status_code == 200
    assert response.json() == {"email": EMAIL, "age_band": "18-49"}
    assert fresh.get("/api/me").json()["email"] == EMAIL


# 10
def test_the_password_is_an_argon2_hash_and_no_raw_token_is_stored(
    app: FastAPI, client: TestClient
) -> None:
    register(client)
    token = client.cookies[COOKIE]

    with app.state.engine.connect() as connection:
        stored_password = connection.execute(text("SELECT password_hash FROM users")).scalar_one()
        stored_tokens = connection.execute(text("SELECT token_hash FROM sessions")).scalars().all()

    assert stored_password.startswith("$argon2id$")
    assert PASSWORD not in stored_password
    assert stored_tokens == [hashlib.sha256(token.encode()).hexdigest()]


def test_no_birth_date_or_raw_password_column_exists(app: FastAPI) -> None:
    with app.state.engine.connect() as connection:
        names = (
            connection.execute(
                text(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'users'"
                )
            )
            .scalars()
            .all()
        )

    assert not [name for name in names if "birth" in name or name == "password"]


# 11
@pytest.mark.parametrize("action", ["register", "login"])
def test_the_cookie_is_http_only_same_site_lax_and_lasts_7_days(
    action: str, client: TestClient
) -> None:
    register(client)
    response = (
        login(TestClient(client.app))
        if action == "login"
        else register(TestClient(client.app), email="bo@example.com")
    )

    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith(f"{COOKIE}=")
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "max-age=604800" in cookie
    assert "path=/" in cookie


# Checklist: a database error leaves no private text in the log
def test_a_database_error_during_register_leaves_no_email_or_password_in_the_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    broken = TestClient(create_app(load_settings({"DATABASE_URL": UNREACHABLE})))

    with caplog.at_level(logging.DEBUG):
        response = register(broken, email="private.person@example.com", password="hunter2-hunter2")

    assert response.status_code == 500
    for private in ("private.person", "hunter2", "s3cret-pw"):
        assert private not in response.text
        assert private not in caplog.text
    assert all(record.exc_info is None for record in caplog.records)
