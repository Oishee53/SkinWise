"""The safety gate as a route guard. The guarded route exists only in this test."""

from typing import Any

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.api.deps import require_safety_gate
from app.domain.safety_rules import WarningSign

PASSWORD = "a-long-test-password"  # a test value, not a real password
GUARDED = "/api/test-guarded"


@pytest.fixture
def guarded_app(app: FastAPI) -> FastAPI:
    def guarded() -> dict[str, bool]:
        return {"allowed": True}

    app.add_api_route(GUARDED, guarded, dependencies=[Depends(require_safety_gate)])
    return app


def log_in(app: FastAPI, email: str = "ana@example.com", *, register: bool = False) -> TestClient:
    client = TestClient(app)
    if register:
        body = {"email": email, "password": PASSWORD, "age_band": "18-49"}
        assert client.post("/api/auth/register", json=body).status_code == 201
    else:
        assert (
            client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code
            == 200
        )
    return client


def answers(*yes: WarningSign) -> dict[str, Any]:
    return {
        "warning_signs": {sign.value: ("yes" if sign in yes else "no") for sign in WarningSign},
        "health": {
            "pregnant": "no",
            "prescription": "no",
            "isotretinoin_now": "no",
            "isotretinoin_finished": "no",
            "procedure": "no",
            "conditions": {"selected": [], "skipped": False},
        },
    }


def refused(client: TestClient) -> bool:
    response = client.get(GUARDED)
    if response.status_code == 403:
        assert response.json()["code"] == "safety_check_required"
        assert set(response.json()) == {"code", "message", "next_action"}
        return True
    assert response.status_code == 200
    return False


def test_a_visitor_who_is_not_logged_in_gets_401(guarded_app: FastAPI) -> None:
    assert TestClient(guarded_app).get(GUARDED).status_code == 401


def test_a_new_user_with_no_assessment_is_refused(guarded_app: FastAPI) -> None:
    assert refused(log_in(guarded_app, register=True))


def test_the_guard_refuses_after_a_stop_and_allows_after_a_fresh_proceed(
    guarded_app: FastAPI,
) -> None:
    client = log_in(guarded_app, register=True)

    client.post("/api/safety/assessments", json=answers())
    assert not refused(client)

    client.post("/api/safety/assessments", json=answers(WarningSign.CHANGED_MOLE))
    assert refused(client)

    client.post("/api/safety/assessments", json=answers())
    assert not refused(client)


def test_a_proceed_from_an_earlier_login_session_is_not_enough(guarded_app: FastAPI) -> None:
    first = log_in(guarded_app, register=True)
    first.post("/api/safety/assessments", json=answers())
    assert not refused(first)

    second = log_in(guarded_app)

    assert refused(second)


def test_a_stop_made_in_another_session_blocks_this_one(guarded_app: FastAPI) -> None:
    first = log_in(guarded_app, register=True)
    first.post("/api/safety/assessments", json=answers())
    second = log_in(guarded_app)

    second.post("/api/safety/assessments", json=answers(WarningSign.FACE_SWELLING))

    assert refused(first)


def test_an_assessment_12_hours_old_is_refused_and_11_hours_is_allowed(
    guarded_app: FastAPI,
) -> None:
    client = log_in(guarded_app, register=True)
    client.post("/api/safety/assessments", json=answers())

    def age(interval: str) -> None:
        with guarded_app.state.engine.begin() as connection:
            connection.execute(
                text(f"UPDATE safety_assessments SET created_at = now() - interval '{interval}'")
            )

    age("11 hours 59 minutes")
    assert not refused(client)
    age("12 hours 1 minute")
    assert refused(client)


def test_an_assessment_made_under_older_rules_is_refused(guarded_app: FastAPI) -> None:
    client = log_in(guarded_app, register=True)
    client.post("/api/safety/assessments", json=answers())
    assert not refused(client)

    with guarded_app.state.engine.begin() as connection:
        connection.execute(text("UPDATE safety_assessments SET rules_version = 'an-older-version'"))

    assert refused(client)


def test_another_users_stop_does_not_close_this_users_gate(guarded_app: FastAPI) -> None:
    bo = log_in(guarded_app, "bo@example.com", register=True)
    bo.post("/api/safety/assessments", json=answers())
    ana = log_in(guarded_app, register=True)

    ana.post("/api/safety/assessments", json=answers(WarningSign.FACE_SWELLING))

    assert not refused(bo)


def test_another_users_proceed_does_not_open_the_gate(guarded_app: FastAPI) -> None:
    ana = log_in(guarded_app, register=True)
    ana.post("/api/safety/assessments", json=answers())
    bo = log_in(guarded_app, "bo@example.com", register=True)

    assert refused(bo)
    assert not refused(ana)


# The clock of Docker on Windows can jump back (185 seconds seen on 2026-12-27).


def clock_jumped_back(app: FastAPI) -> None:
    """As if everything saved so far was saved by a clock that ran three minutes ahead."""
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE safety_assessments SET created_at = created_at + interval '185 seconds'")
        )


def test_a_reaction_stop_closes_the_gate_also_after_the_clock_jumped_back(
    guarded_app: FastAPI,
) -> None:
    client = log_in(guarded_app, register=True)
    client.post("/api/safety/assessments", json=answers())
    clock_jumped_back(guarded_app)

    stop = client.post("/api/reactions", json={"warning_sign": "breathing"})

    assert stop.json()["stop"]["outcome"] == "EMERGENCY"
    assert refused(client)


def test_the_last_safety_check_counts_also_after_the_clock_jumped_back(
    guarded_app: FastAPI,
) -> None:
    client = log_in(guarded_app, register=True)
    client.post("/api/safety/assessments", json=answers())
    clock_jumped_back(guarded_app)

    client.post("/api/safety/assessments", json=answers(WarningSign.CHANGED_MOLE))
    assert refused(client)
    client.post("/api/safety/assessments", json=answers(WarningSign.FACE_SWELLING))
    assert refused(client)
    client.post("/api/safety/assessments", json=answers())
    assert not refused(client)


def test_another_users_later_time_does_not_move_this_users_result(guarded_app: FastAPI) -> None:
    bo = log_in(guarded_app, "bo@example.com", register=True)
    bo.post("/api/safety/assessments", json=answers())
    clock_jumped_back(guarded_app)
    ana = log_in(guarded_app, register=True)
    ana.post("/api/safety/assessments", json=answers())

    with guarded_app.state.engine.begin() as connection:
        in_the_future = connection.execute(
            text("SELECT count(*) FROM safety_assessments WHERE created_at > now()")
        ).scalar_one()
    assert in_the_future == 1  # only bo's
