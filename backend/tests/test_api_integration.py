import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.db.session import Base, get_db


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_and_roles(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    roles_res = client.get("/api/v1/roles")
    assert roles_res.status_code == 200
    titles = {r["title"] for r in roles_res.json()}
    assert {"Software Engineer", "Data Analyst", "Project Manager", "Defence Operations Officer"}.issubset(titles)


def test_mandatory_intake_fields_enforced(client):
    # Missing consent
    res = client.post("/api/v1/assessment/start", json={
        "full_name": "Asha Verma", "consent_given": False, "domain_variant": "corporate",
        "age": 26, "gender": "Female", "region": "North"
    })
    assert res.status_code == 400

    # Blank name
    res2 = client.post("/api/v1/assessment/start", json={
        "full_name": " ", "consent_given": True, "domain_variant": "corporate",
        "age": 26, "gender": "Female", "region": "North"
    })
    assert res2.status_code == 400

    # Blank gender/region
    res3 = client.post("/api/v1/assessment/start", json={
        "full_name": "Asha Verma", "consent_given": True, "domain_variant": "corporate",
        "age": 26, "gender": "", "region": "North"
    })
    assert res3.status_code == 400


def test_part1_non_alternating_polarity_and_mandatory_justification(client):
    start_res = client.post("/api/v1/assessment/start", json={
        "full_name": "Riya Kapoor", "consent_given": True, "domain_variant": "corporate",
        "age": 25, "gender": "Female", "region": "West"
    })
    assert start_res.status_code == 200
    assessment_id = start_res.json()["assessment_id"]

    battery = client.get("/api/v1/assessment/battery?domain_variant=corporate").json()
    assert len(battery["self_report_items"]) == 10
    assert len(battery["sjt_items"]) == 14
    assert len(battery["forced_choice_items"]) == 8

    # Verify Part 1 polarity sequence is non-alternating (+, -, -, -, +, +, -, -, +, +)
    polarities = [
        "+" if itm["options"][0]["score"] == 0.0 else "-"
        for itm in battery["self_report_items"]
    ]
    assert polarities == ["+", "-", "-", "-", "+", "+", "-", "-", "+", "+"]

    # Missing free-text justification on SJT must fail with 400
    bad_payload = [{
        "item_id": battery["sjt_items"][0]["id"],
        "selected_option": battery["sjt_items"][0]["options"][0]["id"],
        "latency_ms": 3500.0,
        "answer_change_count": 0,
        "free_text_justification": ""
    }]
    bad_sub = client.post("/api/v1/assessment/submit", json={"assessment_id": assessment_id, "responses": bad_payload})
    assert bad_sub.status_code == 400


def test_full_end_to_end_assessment_role_differentiation_and_exports(client):
    # Submit an Engineering-aligned candidate
    start_res = client.post(
        "/api/v1/assessment/start",
        json={"full_name": "Vikram Rao", "consent_given": True, "domain_variant": "corporate", "age": 27, "gender": "Male", "region": "South"},
    )
    assert start_res.status_code == 200
    assessment_id = start_res.json()["assessment_id"]

    corp_battery = client.get("/api/v1/assessment/battery?domain_variant=corporate").json()
    responses = []
    for itm in corp_battery["self_report_items"]:
        # High Openness & Conscientiousness, lower Extraversion
        is_rev = itm["options"][0]["score"] == 1.0
        if itm["target_trait"] == "Extraversion":
            opt = "5" if is_rev else "1"
        else:
            opt = "1" if is_rev else "5"
        responses.append({"item_id": itm["id"], "selected_option": opt, "latency_ms": 2200.0, "answer_change_count": 0})

    for itm in corp_battery["sjt_items"]:
        # Prefer Software Engineer affinity when present, else highest score option
        se_opt = next((o for o in itm["options"] if o.get("role_affinity") == "Software Engineer"), None)
        best_opt = se_opt or max(itm["options"], key=lambda o: o["score"])
        responses.append({
            "item_id": itm["id"],
            "selected_option": best_opt["id"],
            "latency_ms": 3800.0,
            "answer_change_count": 0,
            "free_text_justification": "I verified service traces, load tests, and regression checks before releasing.",
        })

    for itm in corp_battery["forced_choice_items"]:
        se_opt = next((o for o in itm["options"] if o.get("role_affinity") == "Software Engineer"), None)
        chosen = se_opt or itm["options"][0]
        responses.append({"item_id": itm["id"], "selected_option": chosen["id"], "latency_ms": 3100.0, "answer_change_count": 0})

    sub_res = client.post("/api/v1/assessment/submit", json={"assessment_id": assessment_id, "responses": responses})
    assert sub_res.status_code == 200
    sub_data = sub_res.json()
    assert sub_data["candidate_name"] == "Vikram Rao"
    assert sub_data["fit_scores"]["Software Engineer"]["fit_score"] > sub_data["fit_scores"]["Project Manager"]["fit_score"]

    # Roster lists candidate name and role fits
    roster = client.get("/api/v1/assessments").json()
    vikram_row = next(r for r in roster if r["assessment_id"] == assessment_id)
    assert vikram_row["candidate_name"] == "Vikram Rao"
    assert "Software Engineer" in vikram_row["role_fit_map"]

    # Fetch live report and exports
    rep_res = client.get(f"/api/v1/reports/{assessment_id}")
    assert rep_res.status_code == 200
    rep_data = rep_res.json()
    assert rep_data["candidate_name"] == "Vikram Rao"
    assert rep_data["telemetry_summary"]["total_responses"] == 32
    assert rep_data["telemetry_summary"]["free_text_count"] == 14

    json_exp = client.get(f"/api/v1/reports/{assessment_id}/export?format=json")
    assert json_exp.status_code == 200

    pdf_exp = client.get(f"/api/v1/reports/{assessment_id}/export?format=pdf")
    assert pdf_exp.status_code == 200
    assert pdf_exp.content.startswith(b"%PDF-")
