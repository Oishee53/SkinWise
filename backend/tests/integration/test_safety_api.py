import logging
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.adapters.db.assessment_repository import SqlAssessmentRepository
from app.config import load_settings
from app.domain.safety_rules import RULES_VERSION, WarningSign
from app.main import create_app

PASSWORD = "a-long-test-password"  # a test value, not a real password
UNREACHABLE = "postgresql+psycopg://skinwise:s3cret-pw@127.0.0.1:1/skinwise_test"


def health(**changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "pregnant": "no",
        "prescription": "no",
        "isotretinoin_now": "no",
        "isotretinoin_finished": "no",
        "procedure": "no",
        "conditions": {"selected": [], "skipped": False},
    }
    return {**body, **changes}


def answers(*yes: WarningSign, **health_changes: Any) -> dict[str, Any]:
    signs = {sign.value: ("yes" if sign in yes else "no") for sign in WarningSign}
    return {"warning_signs": signs, "health": health(**health_changes)}


def sign_up(app: FastAPI, email: str = "ana@example.com") -> TestClient:
    client = TestClient(app)
    response = client.post(
        "/api/auth/register", json={"email": email, "password": PASSWORD, "age_band": "18-49"}
    )
    assert response.status_code == 201
    return client


def submit(client: TestClient, body: dict[str, Any]) -> Response:
    return client.post("/api/safety/assessments", json=body)


def count(app: FastAPI, where: str = "true") -> int:
    with app.state.engine.connect() as connection:
        query = text(f"SELECT count(*) FROM safety_assessments WHERE {where}")
        return int(connection.execute(query).scalar_one())


def error_code(response: Response) -> str:
    return str(response.json()["code"])


def test_a_visitor_who_is_not_logged_in_cannot_submit_or_read(app: FastAPI) -> None:
    visitor = TestClient(app)

    assert submit(visitor, answers()).status_code == 401
    assert visitor.get("/api/safety/answers/latest").status_code == 401
    assert count(app) == 0


# 1, 2, 3 ---------------------------------------------------------------------------------


def test_a_full_set_of_no_answers_proceeds_and_is_saved(app: FastAPI) -> None:
    response = submit(sign_up(app), answers())

    assert response.status_code == 200
    body = response.json()
    assert body["outcome"] == "PROCEED"
    assert body["saved"] is True
    assert body["rules_version"] == RULES_VERSION
    assert body["findings"] == []
    assert count(app, "outcome = 'PROCEED'") == 1


def test_a_warning_sign_gives_emergency_and_is_saved(app: FastAPI) -> None:
    response = submit(sign_up(app), answers(WarningSign.FACE_SWELLING))

    assert response.json()["outcome"] == "EMERGENCY"
    assert [item["rule_id"] for item in response.json()["findings"]] == ["R-EMG-01"]
    assert response.json()["saved"] is True
    assert count(app, "outcome = 'EMERGENCY'") == 1


def test_a_dermatologist_stop_says_what_to_bring(app: FastAPI) -> None:
    response = submit(sign_up(app), answers(WarningSign.CHANGED_MOLE))

    body = response.json()
    assert body["outcome"] == "SEE_DERMATOLOGIST"
    assert body["findings"][0]["rule_id"] == "R-DERM-03"
    assert body["what_to_bring"]


def test_perioral_dermatitis_is_a_stop(app: FastAPI) -> None:
    conditions = {"selected": ["eczema", "perioral_dermatitis"], "skipped": False}

    response = submit(sign_up(app), answers(conditions=conditions))

    assert response.json()["outcome"] == "SEE_DERMATOLOGIST"
    assert response.json()["findings"][0]["rule_id"] == "R-DERM-08"


def test_a_partial_submission_with_a_yes_is_a_saved_stop(app: FastAPI) -> None:
    body = {"warning_signs": {"face_swelling": "yes"}}

    response = submit(sign_up(app), body)

    assert response.status_code == 200
    assert response.json()["outcome"] == "EMERGENCY"
    assert response.json()["saved"] is True
    assert count(app, "outcome = 'EMERGENCY'") == 1


def test_a_partial_submission_without_a_yes_is_refused_and_not_saved(app: FastAPI) -> None:
    body = {"warning_signs": {"face_swelling": "no"}}

    response = submit(sign_up(app), body)

    assert response.status_code == 422
    assert error_code(response) == "answers_missing"
    assert count(app) == 0


def test_a_full_set_without_health_answers_is_refused_and_not_saved(app: FastAPI) -> None:
    body = {"warning_signs": answers()["warning_signs"]}

    response = submit(sign_up(app), body)

    assert error_code(response) == "answers_missing"
    assert count(app) == 0


def test_skipping_a_warning_sign_is_refused_and_not_saved(app: FastAPI) -> None:
    body = answers()
    body["warning_signs"]["changed_mole"] = "skip"

    response = submit(sign_up(app), body)

    assert response.status_code == 422
    assert error_code(response) == "skip_not_allowed"
    assert count(app) == 0


def test_skipping_isotretinoin_now_is_refused_and_not_saved(app: FastAPI) -> None:
    response = submit(sign_up(app), answers(isotretinoin_now="skip"))

    assert error_code(response) == "skip_not_allowed"
    assert count(app) == 0


def test_isotretinoin_now_is_a_stop_when_the_pregnancy_question_is_skipped(app: FastAPI) -> None:
    body = submit(sign_up(app), answers(isotretinoin_now="yes", pregnant="skip")).json()

    assert body["outcome"] == "SEE_DERMATOLOGIST"
    assert "pregnancy question" in body["findings"][0]["message"]


def test_isotretinoin_now_proceeds_with_gentle_products_only(app: FastAPI) -> None:
    body = submit(sign_up(app), answers(isotretinoin_now="yes")).json()

    assert body["outcome"] == "PROCEED_WITH_CAUTION"
    assert [item["rule_id"] for item in body["findings"]] == ["R-ISO-02"]
    assert body["exclusions"]["no_targeted_actives"] is True
    assert {"FRAGRANCE", "BENZOYL_PEROXIDE"} <= set(body["exclusions"]["excluded_tags"])


def test_a_sign_that_does_not_exist_is_refused(app: FastAPI) -> None:
    body = answers()
    body["warning_signs"]["made_up_sign"] = "no"

    response = submit(sign_up(app), body)

    assert response.status_code == 422
    assert count(app) == 0


def test_a_skipped_health_question_gives_the_careful_result(app: FastAPI) -> None:
    response = submit(sign_up(app), answers(pregnant="skip"))

    body = response.json()
    assert body["outcome"] == "PROCEED_WITH_CAUTION"
    assert {"RETINOID", "HYDROQUINONE", "SALICYLIC_ACID"} <= set(
        body["exclusions"]["excluded_tags"]
    )
    assert body["exclusions"]["prefer_mineral_sunscreen"] is True
    assert body["exclusions"]["notes"]


def test_skipping_the_condition_question_applies_both_rules_and_is_not_a_stop(
    app: FastAPI,
) -> None:
    response = submit(sign_up(app), answers(conditions={"selected": [], "skipped": True}))

    body = response.json()
    assert body["outcome"] == "PROCEED_WITH_CAUTION"
    assert [item["rule_id"] for item in body["findings"]] == ["R-COND-01", "R-COND-02"]


def test_skipped_and_selected_conditions_together_are_refused(app: FastAPI) -> None:
    conditions = {"selected": ["eczema"], "skipped": True}

    response = submit(sign_up(app), answers(conditions=conditions))

    assert response.status_code == 422
    assert count(app) == 0


# 12 --------------------------------------------------------------------------------------


def break_saving(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_add(self: SqlAssessmentRepository, record: object) -> None:
        raise OperationalError(
            "INSERT INTO safety_assessments", {"answers": "pregnant eczema"}, Exception("boom")
        )

    monkeypatch.setattr(SqlAssessmentRepository, "add", failing_add)


def test_a_stop_is_still_returned_when_saving_it_fails(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = sign_up(app)
    break_saving(monkeypatch)

    response = submit(client, answers(WarningSign.FACE_SWELLING))

    assert response.status_code == 200
    assert response.json()["outcome"] == "EMERGENCY"
    assert response.json()["saved"] is False
    assert count(app) == 0


def test_a_proceed_is_an_error_when_saving_it_fails_and_nothing_is_saved(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = sign_up(app)
    break_saving(monkeypatch)

    response = submit(client, answers())

    assert response.status_code == 503
    assert error_code(response) == "safety_check_unavailable"
    assert "PROCEED" not in response.text
    assert count(app) == 0


# 13 --------------------------------------------------------------------------------------


def test_a_database_error_leaves_no_answers_in_the_log(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    client = sign_up(app)
    break_saving(monkeypatch)
    body = answers(
        WarningSign.CHANGED_MOLE,
        pregnant="yes",
        conditions={"selected": ["eczema"], "skipped": False},
    )

    with caplog.at_level(logging.DEBUG):
        submit(client, body)
        submit(client, answers(pregnant="yes"))

    assert "OperationalError" in caplog.text
    # Values only: SQL statement text may name a column, but no value may appear.
    for private in ("pregnan", "eczema", "mole", "boom"):
        assert private not in caplog.text.lower()
    assert all(record.exc_info is None for record in caplog.records)


def test_a_database_error_with_the_database_down_shows_no_answers_in_the_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    broken = TestClient(create_app(load_settings({"DATABASE_URL": UNREACHABLE})))

    with caplog.at_level(logging.DEBUG):
        response = submit(broken, answers(WarningSign.CHANGED_MOLE, pregnant="yes"))

    assert response.status_code >= 400
    for private in ("pregnan", "mole", "s3cret-pw"):
        assert private not in caplog.text.lower() + response.text.lower()


# 14 --------------------------------------------------------------------------------------


def latest(client: TestClient) -> dict[str, Any]:
    response = client.get("/api/safety/answers/latest")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def test_there_are_no_answers_to_pre_fill_the_first_time(app: FastAPI) -> None:
    assert latest(sign_up(app)) == {
        "answered_at": None,
        "older_than_30_days": False,
        "health": None,
    }


def test_the_latest_answers_are_the_health_answers_and_never_the_warning_signs(
    app: FastAPI,
) -> None:
    client = sign_up(app)
    submit(client, answers(pregnant="yes", conditions={"selected": ["eczema"], "skipped": False}))

    response = client.get("/api/safety/answers/latest")

    body = response.json()
    assert body["health"] == health(
        pregnant="yes", conditions={"selected": ["eczema"], "skipped": False}
    )
    assert body["older_than_30_days"] is False
    assert body["answered_at"]
    assert "warning" not in response.text
    for sign in WarningSign:
        assert sign.value not in response.text


def test_the_latest_answers_say_when_they_are_older_than_30_days(app: FastAPI) -> None:
    client = sign_up(app)
    submit(client, answers())
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE safety_assessments SET created_at = now() - interval '30 days 1 hour'")
        )

    assert latest(client)["older_than_30_days"] is True


def test_answers_from_29_days_ago_are_not_old(app: FastAPI) -> None:
    client = sign_up(app)
    submit(client, answers())
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE safety_assessments SET created_at = now() - interval '29 days'")
        )

    assert latest(client)["older_than_30_days"] is False


def test_a_partial_stop_does_not_replace_the_health_answers_to_pre_fill(app: FastAPI) -> None:
    client = sign_up(app)
    submit(client, answers(procedure="yes"))
    submit(client, {"warning_signs": {"face_swelling": "yes"}})

    assert latest(client)["health"]["procedure"] == "yes"


def test_one_user_never_sees_another_users_answers(app: FastAPI) -> None:
    ana = sign_up(app, "ana@example.com")
    bo = sign_up(app, "bo@example.com")
    submit(ana, answers(pregnant="yes"))

    assert latest(bo) == {"answered_at": None, "older_than_30_days": False, "health": None}
    assert latest(ana)["health"]["pregnant"] == "yes"


# test tools ------------------------------------------------------------------------------


def test_the_test_tool_moves_stored_dates_back_for_this_account_only(app: FastAPI) -> None:
    ana = sign_up(app, "ana@example.com")
    bo = sign_up(app, "bo@example.com")
    submit(ana, answers())
    submit(bo, answers())

    response = ana.post("/api/test-tools/age-data", json={"days": 31})

    assert response.status_code == 204
    assert latest(ana)["older_than_30_days"] is True
    assert latest(bo)["older_than_30_days"] is False


def test_the_test_tool_does_not_exist_unless_it_is_switched_on() -> None:
    settings = load_settings({"DATABASE_URL": UNREACHABLE})
    assert settings.enable_test_tools is False

    response = TestClient(create_app(settings)).post("/api/test-tools/age-data", json={"days": 31})

    assert response.status_code == 404
