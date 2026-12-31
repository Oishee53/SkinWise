"""Features B to D through the API: own routine, searches, patch test, reactions, check-ins.

Runs on the labelled sample catalogue and the fake AI; nothing calls Skinnora or Claude.
"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text

from app.adapters.db.product_repository import SqlProductRepository
from app.adapters.fake_llm import FakeLlm
from app.domain.routine_rules import Category
from app.domain.safety_rules import WarningSign

PASSWORD = "a-long-test-password"  # a test value, not a real password

pytestmark = pytest.mark.usefixtures("catalogue")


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


def answers(*yes: WarningSign, **changes: Any) -> dict[str, Any]:
    signs = {sign.value: ("yes" if sign in yes else "no") for sign in WarningSign}
    product_reaction = changes.pop("product_reaction", None)
    body: dict[str, Any] = {"warning_signs": signs, "health": health(**changes)}
    if product_reaction is not None:
        body["product_reaction"] = product_reaction
    return body


PROFILE: dict[str, Any] = {
    "skin_type": "oily",
    "acne_prone": "yes",
    "dehydrated": "no",
    "sensitive": "no",
    "top_goal": "breakouts",
    "other_concerns": [],
    "weather": "hot_humid",
    "air_conditioning": False,
    "avoid_list": [],
    "budget_bdt": 2500,
}


def ready(app: FastAPI, email: str = "ana@example.com", **health_changes: Any) -> TestClient:
    """Signed up, profile saved and a proceed from the safety check."""
    # Every write must be JSON (the CSRF check), also a DELETE or a POST without a body.
    client = TestClient(app, headers={"Content-Type": "application/json"})
    response = client.post(
        "/api/auth/register", json={"email": email, "password": PASSWORD, "age_band": "18-49"}
    )
    assert response.status_code == 201
    assert client.put("/api/profile", json=PROFILE).status_code == 200
    check = client.post("/api/safety/assessments", json=answers(**health_changes))
    assert check.status_code == 200
    assert check.json()["outcome"] in ("PROCEED", "PROCEED_WITH_CAUTION")
    return client


def product_id(client: TestClient, name: str) -> str:
    found = client.get("/api/products", params={"name": name})
    assert found.status_code == 200, found.text
    return str(found.json()[0]["id"])


def code(response: Response) -> str:
    return str(response.json()["code"])


def age(client: TestClient, days: int) -> None:
    response = client.post("/api/test-tools/age-data", json={"days": days, "scope": "all"})
    assert response.status_code == 204


def replace_search(client: TestClient, category: str) -> dict[str, Any]:
    response = client.post("/api/searches", json={"mode": "REPLACE", "category": category})
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def choose_first(client: TestClient, category: str) -> dict[str, Any]:
    search = replace_search(client, category)
    assert search["recommendations"], search
    chosen = client.post(
        "/api/routine-items/choose",
        json={"recommendation_id": search["recommendations"][0]["id"]},
    )
    assert chosen.status_code == 201, chosen.text
    item: dict[str, Any] = chosen.json()
    return item


# Feature B: my routine -------------------------------------------------------------------


def test_own_products_from_the_catalogue_and_typed_lists_are_checked_together(
    app: FastAPI,
) -> None:
    client = ready(app)
    retinol = client.post(
        "/api/routine/own-products",
        json={
            "category": "MOISTURISER",
            "time_of_day": "EVENING",
            "product_id": product_id(client, "Retinol Night"),
        },
    )
    assert retinol.status_code == 201, retinol.text
    typed = client.post(
        "/api/routine/own-products",
        json={
            "category": "TARGETED",
            "time_of_day": "EVENING",
            "name": "My acid toner",
            "ingredient_text": "Water, Glycolic Acid, Glycerin, Butylene Glycol, Panthenol",
        },
    )
    assert typed.status_code == 201, typed.text
    assert typed.json()["list_notice"] is None

    routine = client.get("/api/routine").json()
    assert routine["sample_catalogue"] is True
    rule_ids = {rule for finding in routine["findings"] for rule in finding["rule_ids"]}
    assert "R-CLASH-01" in rule_ids or "R-CLASH-02" in rule_ids, routine["findings"]
    assert all(m for finding in routine["findings"] for m in finding["messages"])


def test_a_cut_short_list_saves_the_product_as_unknown(app: FastAPI) -> None:
    client = ready(app)
    added = client.post(
        "/api/routine/own-products",
        json={
            "category": "CLEANSER",
            "time_of_day": "BOTH",
            "name": "Old cleanser",
            "ingredient_text": "Water, Retinol, Glycerin...",
        },
    )
    assert added.status_code == 201
    assert "unknown" in added.json()["list_notice"]
    routine = client.get("/api/routine").json()
    assert routine["unknown_item_ids"] == [added.json()["item"]["id"]]


def test_at_most_12_own_products_and_removing_one(app: FastAPI) -> None:
    client = ready(app)
    body = {"category": "OTHER", "time_of_day": "MORNING", "name": "Mist"}
    ids = [
        client.post("/api/routine/own-products", json=body).json()["item"]["id"] for _ in range(12)
    ]
    too_many = client.post("/api/routine/own-products", json=body)
    assert too_many.status_code == 422
    assert code(too_many) == "too_many_products"
    assert client.delete(f"/api/routine/own-products/{ids[0]}").status_code == 204
    assert client.post("/api/routine/own-products", json=body).status_code == 201


def test_ingredients_are_explained_with_unknown_names_left_unguessed(app: FastAPI) -> None:
    client = ready(app)
    explained = client.get(f"/api/products/{product_id(client, 'Barrier Cream')}/ingredients")
    assert explained.status_code == 200
    body = explained.json()
    assert body["readable"] is True
    names = {i["label_name"]: i for i in body["ingredients"]}
    assert names["Ceramide NP"]["known"] is True
    assert body["lookup_links"] and "not medical advice" in body["note"]


def test_another_users_items_cannot_be_seen_or_removed(app: FastAPI) -> None:
    ana = ready(app)
    item = ana.post(
        "/api/routine/own-products",
        json={"category": "OTHER", "time_of_day": "MORNING", "name": "Mist"},
    ).json()["item"]
    ben = ready(app, "ben@example.com")
    assert ben.delete(f"/api/routine/own-products/{item['id']}").status_code == 404
    assert ben.get(f"/api/routine/items/{item['id']}/ingredients").status_code == 404
    assert ben.get("/api/routine").json()["items"] == []


# Feature C: searches ---------------------------------------------------------------------


def test_searching_needs_a_passed_safety_check(app: FastAPI) -> None:
    client = TestClient(app)
    client.post(
        "/api/auth/register",
        json={"email": "new@example.com", "password": PASSWORD, "age_band": "18-49"},
    )
    response = client.post("/api/searches", json={"mode": "REPLACE", "category": "CLEANSER"})
    assert response.status_code == 403
    assert code(response) == "safety_check_required"


def test_results_pass_every_fixed_filter(app: FastAPI) -> None:
    client = ready(app)
    for category in ("CLEANSER", "MOISTURISER", "SUNSCREEN", "TARGETED"):
        search = replace_search(client, category)
        assert search["status"] in ("DONE", "NO_MATCH")
        for rec in search["recommendations"]:
            product = rec["product"]
            assert product["category"] == category
            assert product["in_stock"] is True
            assert product["price_bdt"] is not None and product["price_bdt"] <= 2500
            assert product["sample"] is True and product["shop_url"] is None
            assert any("Patch test" in caution for caution in rec["cautions"])


def test_pregnancy_answers_remove_retinoids_from_results(app: FastAPI) -> None:
    client = ready(app, pregnant="yes")
    names = [
        rec["product"]["name"]
        for category in ("MOISTURISER", "TARGETED")
        for rec in replace_search(client, category)["recommendations"]
    ]
    assert not any("Retin" in name for name in names), names


def test_taking_isotretinoin_still_gives_gentle_basics_but_no_treatment(app: FastAPI) -> None:
    client = ready(app, isotretinoin_now="yes")

    moisturisers = replace_search(client, "MOISTURISER")["recommendations"]
    sunscreens = replace_search(client, "SUNSCREEN")["recommendations"]

    assert moisturisers and sunscreens
    assert all("SPF" in rec["product"]["name"] for rec in sunscreens)
    for rec in (*moisturisers, *sunscreens):
        assert any("doctor who prescribed isotretinoin" in caution for caution in rec["cautions"])
    assert replace_search(client, "TARGETED")["recommendations"] == []


def test_when_the_ai_is_down_results_follow_the_knowledge_base_with_a_banner(
    app: FastAPI,
) -> None:
    client = ready(app)
    FakeLlm.set_down(True)
    search = replace_search(client, "SUNSCREEN")
    assert search["ai_used"] is False
    assert any("ingredient knowledge base" in banner for banner in search["banners"])
    first = search["recommendations"][0]
    assert first["matches"][0]["need"] == "breakouts"  # the top goal, not the lowest price
    assert "breakouts" in first["reason"] and first["reason_is_ai"] is False


def test_a_whole_routine_may_have_a_strong_serum_because_it_has_a_sunscreen(app: FastAPI) -> None:
    client = ready(app)
    client.put("/api/profile", json={**PROFILE, "top_goal": "fine_lines", "acne_prone": "no"})
    FakeLlm.set_down(True)
    plan = client.post("/api/searches", json={"mode": "SCRATCH"}).json()
    treatment = next(r for r in plan["recommendations"] if r["category"] == "TARGETED")
    assert "Retinal" in treatment["product"]["name"] or "AHA" in treatment["product"]["name"]
    assert any("no clash" in step for step in plan["agent_steps"])
    assert client.post("/api/routine-items/plan", json={"search_id": plan["id"]}).status_code == 201


def test_a_whole_routine_from_scratch_is_planned_and_started_one_at_a_time(app: FastAPI) -> None:
    client = ready(app)
    search = client.post("/api/searches", json={"mode": "SCRATCH"})
    assert search.status_code == 201, search.text
    plan = search.json()
    assert plan["status"] == "DONE"
    categories = [rec["category"] for rec in plan["recommendations"]]
    assert categories[:3] == ["CLEANSER", "MOISTURISER", "SUNSCREEN"]

    started = client.post("/api/routine-items/plan", json={"search_id": plan["id"]})
    assert started.status_code == 201, started.text
    items = started.json()
    assert [i["status"] for i in items][0] == "PATCH_TESTING"
    assert all(i["status"] == "PLANNED" for i in items[1:])

    locked = client.post(f"/api/plans/{items[0]['plan_id']}/start-next")
    assert locked.status_code == 409


# Slice 6a: patch test and start using ----------------------------------------------------


def test_the_patch_test_runs_7_full_days_and_only_one_at_a_time(app: FastAPI) -> None:
    client = ready(app)
    item = choose_first(client, "MOISTURISER")
    assert item["status"] == "PATCH_TESTING" and item["patch_day"] == 1

    second = replace_search(client, "SUNSCREEN")
    refused = client.post(
        "/api/routine-items/choose",
        json={"recommendation_id": second["recommendations"][0]["id"]},
    )
    assert refused.status_code == 409

    early = client.post(f"/api/routine-items/{item['id']}/start-using")
    assert early.status_code == 409
    assert code(early) == "patch_test_not_done"

    age(client, 7)
    client.post("/api/safety/assessments", json=answers())  # the gate lasts 12 hours
    started = client.post(f"/api/routine-items/{item['id']}/start-using")
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "IN_USE"


def test_stopping_because_it_did_not_suit_keeps_it_out_of_results(app: FastAPI) -> None:
    client = ready(app)
    item = choose_first(client, "CLEANSER")
    stopped = client.post(f"/api/routine-items/{item['id']}/stop", json={"did_not_suit": True})
    assert stopped.status_code == 200
    assert stopped.json()["status"] == "STOPPED"
    again = replace_search(client, "CLEANSER")
    assert item["product_id"] not in [rec["product"]["id"] for rec in again["recommendations"]]


# Slices 6b and 6c: reactions -------------------------------------------------------------


def test_a_tapped_warning_sign_stops_the_product_and_closes_the_gate(app: FastAPI) -> None:
    client = ready(app)
    item = choose_first(client, "MOISTURISER")
    report = client.post(
        "/api/reactions", json={"warning_sign": "face_swelling", "item_id": item["id"]}
    )
    assert report.status_code == 201
    result = report.json()
    assert result["kind"] == "stop"
    assert result["stop"]["outcome"] == "EMERGENCY"
    assert result["not_a_diagnosis"]

    history = client.get("/api/history").json()
    assert history["items"][0]["status"] == "STOPPED"
    assert [e["reason"] for e in history["exclusions"]] == ["RED_FLAG"]
    closed = client.post("/api/searches", json={"mode": "REPLACE", "category": "CLEANSER"})
    assert closed.status_code == 403

    # The safety form now asks R-DERM-07 until a proceed.
    assert client.get("/api/safety/form").json() == {"product_reaction_required": True}
    missing = client.post("/api/safety/assessments", json=answers())
    assert missing.status_code == 422
    yes = client.post("/api/safety/assessments", json=answers(product_reaction="yes"))
    assert yes.json()["outcome"] == "SEE_DERMATOLOGIST"
    no = client.post("/api/safety/assessments", json=answers(product_reaction="no"))
    assert no.json()["outcome"] == "PROCEED"
    assert client.get("/api/safety/form").json() == {"product_reaction_required": False}


def test_a_typed_message_with_a_warning_word_asks_before_any_ai_and_blocks_the_gate(
    app: FastAPI,
) -> None:
    client = ready(app)
    item = choose_first(client, "MOISTURISER")
    FakeLlm.set_down(True)  # the keyword check must work without the AI
    report = client.post(
        "/api/reactions", json={"message": "My lips feel a bit swollen after the cream"}
    )
    assert report.status_code == 201
    result = report.json()
    assert result["kind"] == "question"
    assert "face_swelling" in [s["id"] for s in result["report"]["waiting_signs"]]

    gated = client.post("/api/searches", json={"mode": "REPLACE", "category": "CLEANSER"})
    assert gated.status_code == 403
    assert code(gated) == "reaction_question_waiting"
    report_id = result["report"]["id"]
    assert client.delete(f"/api/reactions/{report_id}").status_code == 409

    answered = client.post(f"/api/reactions/{report_id}/answer", json={"has_sign": True})
    assert answered.json()["kind"] == "stop"
    items = client.get("/api/history").json()["items"]
    assert [i["status"] for i in items if i["id"] == item["id"]] == ["STOPPED"]


def test_a_mild_reaction_read_by_the_ai_stops_the_item_and_deleting_restores_it(
    app: FastAPI,
) -> None:
    client = ready(app)
    item = choose_first(client, "SUNSCREEN")
    first_word = item["label"].split()[-1]
    report = client.post(
        "/api/reactions",
        json={"message": f"The {first_word} made my cheeks red and itchy within hours"},
    )
    assert report.status_code == 201, report.text
    result = report.json()
    if result["kind"] == "needs_pick":  # the fake AI could not tell which product
        result = client.patch(
            f"/api/reactions/{result['report']['id']}",
            json={"item_id": item["id"], "symptoms": ["redness", "itching"]},
        ).json()
    assert result["kind"] == "recorded"
    assert result["report"]["routine_item_id"] == item["id"]
    assert client.get("/api/history").json()["items"][0]["status"] == "STOPPED"

    assert client.delete(f"/api/reactions/{result['report']['id']}").status_code == 204
    restored = client.get("/api/history").json()
    assert restored["items"][0]["status"] == "PATCH_TESTING"
    assert restored["reports"] == []


def test_an_off_topic_message_is_saved_and_answered_with_fixed_text(app: FastAPI) -> None:
    client = ready(app)
    result = client.post("/api/reactions", json={"message": "What is the weather today?"}).json()
    assert result["kind"] == "off_topic"
    assert len(client.get("/api/reactions").json()) == 1


# Slice 7a: check-ins ---------------------------------------------------------------------


def started_item(client: TestClient, category: str) -> dict[str, Any]:
    item = choose_first(client, category)
    age(client, 7)
    client.post("/api/safety/assessments", json=answers())
    started = client.post(f"/api/routine-items/{item['id']}/start-using")
    assert started.status_code == 200, started.text
    result: dict[str, Any] = started.json()
    return result


def test_a_basic_product_is_checked_on_day_10_and_stopping_excludes_it(app: FastAPI) -> None:
    client = ready(app)
    item = started_item(client, "CLEANSER")
    assert client.get("/api/checkins/due").json() == []
    age(client, 10)
    due = client.get("/api/checkins/due").json()
    assert [d["item"]["id"] for d in due] == [item["id"]]

    answered = client.post(
        f"/api/checkins/{due[0]['id']}", json={"answer": "stopped", "note": "too drying"}
    )
    assert answered.status_code == 200
    assert answered.json()["step"] == "find_another"
    history = client.get("/api/history").json()
    assert [e["reason"] for e in history["exclusions"]] == ["STOPPED"]
    assert history["checkins"][0]["has_details"] is True
    assert client.delete(f"/api/checkins/{due[0]['id']}/details").status_code == 204
    assert client.get("/api/history").json()["checkins"][0]["has_details"] is False


def test_a_warning_sign_at_a_check_in_stops_like_a_report(app: FastAPI) -> None:
    client = ready(app)
    started_item(client, "MOISTURISER")
    age(client, 10)
    due = client.get("/api/checkins/due").json()
    answered = client.post(f"/api/checkins/{due[0]['id']}", json={"warning_sign": "breathing"})
    assert answered.json()["stop"]["outcome"] == "EMERGENCY"
    assert client.get("/api/checkins/due").json() == []
    assert client.get("/api/safety/form").json()["product_reaction_required"] is True


def test_deleting_the_account_removes_routine_reaction_and_check_in_rows(app: FastAPI) -> None:
    client = ready(app)
    started_item(client, "CLEANSER")
    client.post("/api/reactions", json={"message": "a little dry"})
    assert client.delete("/api/me").status_code == 204
    with app.state.engine.connect() as connection:
        for table in ("routine_items", "reaction_reports", "checkins", "search_runs"):
            assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0


# Gaps found in the audit of 2026-12-23 ---------------------------------------------------


def status_of(client: TestClient, item_id: str) -> str:
    items = client.get("/api/history").json()["items"]
    return next(str(item["status"]) for item in items if item["id"] == item_id)


def mild_report(client: TestClient, item_id: str) -> str:
    result = client.post("/api/reactions", json={"item_id": item_id, "symptoms": ["redness"]})
    assert result.status_code == 201, result.text
    return str(result.json()["report"]["id"])


def warning_sign(client: TestClient, item_id: str | None = None) -> dict[str, Any]:
    result = client.post(
        "/api/reactions", json={"warning_sign": "face_swelling", "item_id": item_id}
    )
    assert result.status_code == 201, result.text
    body: dict[str, Any] = result.json()
    return body


def own_product(client: TestClient, name: str, category: str = "CLEANSER") -> str:
    added = client.post(
        "/api/routine/own-products",
        json={"category": category, "time_of_day": "BOTH", "name": name},
    )
    assert added.status_code == 201, added.text
    return str(added.json()["item"]["id"])


@pytest.mark.parametrize("delete_red_flag_first", [False, True])
@pytest.mark.parametrize("excluded_before", [False, True])
def test_after_a_warning_sign_deleting_reports_never_brings_the_product_back(
    app: FastAPI, delete_red_flag_first: bool, excluded_before: bool
) -> None:
    client = ready(app)
    item = choose_first(client, "MOISTURISER")
    if excluded_before:  # an older, weaker exclusion must not hide the warning sign
        client.post("/api/exclusions", json={"product_id": item["product_id"]})
    mild = mild_report(client, item["id"])
    red = str(warning_sign(client, item["id"])["report"]["id"])

    for report_id in [red, mild] if delete_red_flag_first else [mild, red]:
        assert client.delete(f"/api/reactions/{report_id}").status_code == 204

    assert status_of(client, item["id"]) == "STOPPED"
    assert [e["reason"] for e in client.get("/api/history").json()["exclusions"]] == ["RED_FLAG"]


def test_a_product_with_two_mild_reports_comes_back_only_when_both_are_deleted(
    app: FastAPI,
) -> None:
    client = ready(app)
    item = choose_first(client, "MOISTURISER")
    first, second = mild_report(client, item["id"]), mild_report(client, item["id"])

    client.delete(f"/api/reactions/{first}")
    assert status_of(client, item["id"]) == "STOPPED"
    client.delete(f"/api/reactions/{second}")
    assert status_of(client, item["id"]) == "PATCH_TESTING"


def test_a_warning_sign_without_a_product_can_be_given_one_afterwards(app: FastAPI) -> None:
    client = ready(app)
    item_id = own_product(client, "Night cream", "MOISTURISER")
    report = warning_sign(client)["report"]
    assert report["product_label"] is None
    assert status_of(client, item_id) == "IN_USE"

    named = client.patch(f"/api/reactions/{report['id']}", json={"item_id": item_id})

    assert named.status_code == 200, named.text
    assert named.json()["kind"] == "stop"
    assert named.json()["stop"]["outcome"] == "EMERGENCY"
    assert named.json()["report"]["product_label"] == "Night cream"
    assert status_of(client, item_id) == "STOPPED"
    assert [e["reason"] for e in client.get("/api/history").json()["exclusions"]] == ["RED_FLAG"]


def test_naming_another_product_stops_it_too_and_restores_nothing(app: FastAPI) -> None:
    client = ready(app)
    tested = choose_first(client, "MOISTURISER")
    own = own_product(client, "Old toner", "OTHER")
    report = warning_sign(client)["report"]  # no product named: the patch test is stopped
    assert report["routine_item_id"] == tested["id"]

    assert client.patch(f"/api/reactions/{report['id']}", json={"item_id": own}).status_code == 200

    assert status_of(client, tested["id"]) == "STOPPED"
    assert status_of(client, own) == "STOPPED"
    assert len(client.get("/api/history").json()["exclusions"]) == 2


def test_a_warning_sign_report_cannot_be_given_another_users_product_or_new_symptoms(
    app: FastAPI,
) -> None:
    ana, ben = ready(app), ready(app, "ben@example.com")
    bens = own_product(ben, "Ben's cream")
    url = f"/api/reactions/{warning_sign(ana)['report']['id']}"

    assert ana.patch(url, json={"item_id": bens}).status_code == 404
    assert ana.patch(url, json={"symptoms": ["redness"]}).status_code == 409
    assert ben.patch(url, json={"item_id": bens}).status_code == 404
    assert status_of(ben, bens) == "IN_USE"


def test_a_product_the_user_typed_in_is_not_offered_back(app: FastAPI) -> None:
    client = ready(app)
    offered = replace_search(client, "CLEANSER")["recommendations"][0]["product"]
    typed = own_product(client, offered["name"].upper())

    again = client.post(
        "/api/searches",
        json={"mode": "REPLACE", "category": "CLEANSER", "replaces_item_id": typed},
    ).json()

    assert again["recommendations"]
    assert offered["id"] not in [rec["product"]["id"] for rec in again["recommendations"]]


def test_a_stopped_product_can_be_replaced_through_the_whole_loop(app: FastAPI) -> None:
    client = ready(app)
    item = started_item(client, "CLEANSER")
    client.post(f"/api/routine-items/{item['id']}/stop", json={"did_not_suit": True})

    found = client.post(
        "/api/searches",
        json={"mode": "REPLACE", "category": "CLEANSER", "replaces_item_id": item["id"]},
    ).json()
    assert item["product_id"] not in [rec["product"]["id"] for rec in found["recommendations"]]
    chosen = client.post(
        "/api/routine-items/choose",
        json={"recommendation_id": found["recommendations"][0]["id"]},
    )

    assert chosen.status_code == 201, chosen.text
    assert chosen.json()["replaces_item_id"] == item["id"]


def test_a_warning_sign_the_ai_found_stops_the_product_the_message_named(app: FastAPI) -> None:
    client = ready(app)
    tested = choose_first(client, "MOISTURISER")
    named = own_product(client, "Zebra toner", "OTHER")
    typed = client.post("/api/reactions", json={"message": "lips swollen after the zebra one"})
    report_id = typed.json()["report"]["id"]
    # "No" to the keyword question lets the AI read the message; it finds the sign again.
    asked = client.post(f"/api/reactions/{report_id}/answer", json={"has_sign": False}).json()
    assert asked["kind"] == "question"

    stop = client.post(f"/api/reactions/{report_id}/answer", json={"has_sign": True}).json()

    assert stop["report"]["product_label"] == "Zebra toner"
    assert status_of(client, named) == "STOPPED"
    assert status_of(client, tested["id"]) == "PATCH_TESTING"


def test_saying_no_to_the_ai_question_then_saving_still_stops_the_named_product(
    app: FastAPI,
) -> None:
    client = ready(app)
    named = own_product(client, "Zebra toner", "OTHER")
    typed = client.post("/api/reactions", json={"message": "lips swollen after the zebra one"})
    report_id = typed.json()["report"]["id"]
    for _ in range(2):  # the keyword question, then the AI's own question
        client.post(f"/api/reactions/{report_id}/answer", json={"has_sign": False})
    assert status_of(client, named) == "IN_USE"

    saved = client.patch(
        f"/api/reactions/{report_id}", json={"item_id": named, "symptoms": ["redness"]}
    )

    assert saved.json()["kind"] == "recorded"
    assert status_of(client, named) == "STOPPED"


# Real products (feature 25) ---------------------------------------------------------------


def test_retired_samples_are_not_offered_but_a_used_one_stays_in_the_routine(
    app: FastAPI,
) -> None:
    client = ready(app)
    used = product_id(client, "Gentle Gel Cleanser")
    added = client.post(
        "/api/routine/own-products",
        json={"category": "CLEANSER", "time_of_day": "MORNING", "product_id": used},
    )
    assert added.status_code == 201, added.text

    with app.state.engine.begin() as connection:
        repository = SqlProductRepository(connection)
        repository.retire_samples()
        left = [p for c in Category for p in repository.in_category(c) if p.in_stock]
        assert left == [] and not repository.has_samples()

    routine = client.get("/api/routine").json()
    assert "Gentle Gel Cleanser" in routine["items"][0]["label"]
    assert routine["sample_catalogue"] is False


def test_a_real_product_shows_its_shop_links_and_reviews_and_a_sample_shows_none(
    app: FastAPI,
) -> None:
    client = ready(app)
    slug = "cosrx-low-ph-good-morning-gel-cleanser-150ml"
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE products SET source_url = :url WHERE source_url = :sample"),
            {
                "url": f"https://www.skinnora.com/product/{slug}/",
                "sample": "sample://gentle-gel-cleanser",
            },
        )
    try:
        real = client.get("/api/products", params={"name": "Gentle Gel Cleanser"}).json()[0]
        sample = client.get("/api/products", params={"name": "Low pH Foam"}).json()[0]
    finally:
        with app.state.engine.begin() as connection:
            connection.execute(
                text("UPDATE products SET source_url = :sample WHERE source_url LIKE :url"),
                {"url": f"%{slug}/", "sample": "sample://gentle-gel-cleanser"},
            )
    assert real["shop_url"].startswith("https://www.skinnora.com/")
    assert real["other_shop_url"].startswith("https://skincarebd.com/product/")
    assert {note["liked"] for note in real["reviews"]} == {True, False}
    assert sample["other_shop_url"] is None and sample["reviews"] == []


# Limits -----------------------------------------------------------------------------------


def test_the_11th_search_in_an_hour_is_refused(app: FastAPI) -> None:
    client = ready(app)
    for _ in range(10):
        replace_search(client, "CLEANSER")
    refused = client.post("/api/searches", json={"mode": "REPLACE", "category": "CLEANSER"})
    assert refused.status_code == 429
    assert code(refused) == "too_many_searches"


def test_two_choices_at_the_same_moment_start_only_one_patch_test(app: FastAPI) -> None:
    client = ready(app)
    chosen = [
        replace_search(client, category)["recommendations"][0]["id"]
        for category in ("CLEANSER", "MOISTURISER")
    ]
    together = Barrier(2)

    def choose(rec_id: str) -> Response:
        own = TestClient(app, headers={"Content-Type": "application/json"})
        own.cookies.update(client.cookies)
        together.wait()
        return own.post("/api/routine-items/choose", json={"recommendation_id": rec_id})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(choose, chosen))

    assert sorted(r.status_code for r in responses) == [201, 409]
    refused = next(r for r in responses if r.status_code == 409)
    assert code(refused) == "patch_test_running"
    items = client.get("/api/routine").json()["items"]
    assert [item["status"] for item in items] == ["PATCH_TESTING"]
