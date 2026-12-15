"""Integration tests for FastAPI routes, SQLite persistence, error handling, and static UI."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_and_frontend_serving(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["schemes_loaded"] == 10
    assert body["db_ready"] is True

    html_resp = client.get("/")
    assert html_resp.status_code == 200
    assert "PrajaSahaya" in html_resp.text

    css_resp = client.get("/styles.css")
    assert css_resp.status_code == 200

    js_resp = client.get("/app.js")
    assert js_resp.status_code == 200


def test_schemes_listing_filtering_and_404(client: TestClient) -> None:
    resp = client.get("/api/schemes")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 10

    # Alias /schemes also works
    alias_resp = client.get("/schemes?category=msme_loan")
    assert alias_resp.status_code == 200
    assert alias_resp.json()["total"] == 2

    # Telugu search filter
    te_resp = client.get("/api/schemes", params={"q": "ఆరోగ్యశ్రీ"})
    assert te_resp.status_code == 200
    assert te_resp.json()["total"] == 1
    assert te_resp.json()["schemes"][0]["scheme_id"] == "aarogyasri-health-assurance"

    detail_resp = client.get("/api/schemes/pm-mudra-msme-loan")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["scheme_id"] == "pm-mudra-msme-loan"

    not_found = client.get("/api/schemes/invalid-scheme-id")
    assert not_found.status_code == 404


def test_ask_endpoint_bilingual_and_abstention(client: TestClient) -> None:
    en_resp = client.post(
        "/api/ask",
        json={"query": "What is the coverage limit of Aarogyasri health card?", "language": "en"},
    )
    assert en_resp.status_code == 200
    en_data = en_resp.json()
    assert en_data["abstained"] is False
    assert "aarogyasri-health-assurance" in en_data["matched_scheme_ids"]
    assert len(en_data["citations"]) >= 1

    # Root /ask alias with Telugu query
    te_resp = client.post(
        "/ask",
        json={"query": "రైతు భరోసా పథకం వివరాలు చెప్పండి", "language": "auto"},
    )
    assert te_resp.status_code == 200
    te_data = te_resp.json()
    assert te_data["abstained"] is False
    assert te_data["detected_language"] == "te"
    assert "rythu-bharosa-pm-kisan" in te_data["matched_scheme_ids"]

    # Out-of-scope abstention
    oos_resp = client.post(
        "/api/ask",
        json={"query": "Explain quantum entanglement in superconductors", "language": "auto"},
    )
    assert oos_resp.status_code == 200
    oos_data = oos_resp.json()
    assert oos_data["abstained"] is True
    assert oos_data["citations"] == []

    # Validation error (422) on whitespace-only query
    bad_resp = client.post("/api/ask", json={"query": "   "})
    assert bad_resp.status_code == 422


def test_check_eligibility_endpoints_and_validation(client: TestClient) -> None:
    payload = {
        "age": 28,
        "annual_income_inr": 220000,
        "occupation": "entrepreneur",
        "state": "Telangana",
        "gender": "female",
        "landholding_acres": 0.0,
    }
    resp = client.post("/api/check-eligibility", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["evaluated_count"] == 10
    assert data["eligible_count"] >= 2
    eligible_ids = {r["scheme_id"] for r in data["results"] if r["eligible"]}
    assert {"pm-mudra-msme-loan", "pmegp-msme-subsidy"} <= eligible_ids

    # Alias /check-eligibility
    alias_resp = client.post("/check-eligibility", json={**payload, "scheme_id": "pm-mudra-msme-loan"})
    assert alias_resp.status_code == 200
    assert alias_resp.json()["eligible_count"] == 1

    # Unknown scheme_id returns 404
    missing_resp = client.post("/api/check-eligibility", json={**payload, "scheme_id": "does-not-exist"})
    assert missing_resp.status_code == 404

    # Invalid negative age returns 422
    invalid_resp = client.post("/api/check-eligibility", json={**payload, "age": -5})
    assert invalid_resp.status_code == 422


def test_feedback_persistence_in_sqlite(client: TestClient) -> None:
    fb_payload = {
        "query": "రైతు భరోసా పథకం",
        "scheme_id": "rythu-bharosa-pm-kisan",
        "rating": 5,
        "helpful": True,
        "comment": "Clear Telugu citation",
        "language": "te",
    }
    post_resp = client.post("/api/feedback", json=fb_payload)
    assert post_resp.status_code == 201
    created = post_resp.json()
    assert created["status"] == "recorded"
    assert created["feedback_id"] >= 1

    # Alias /feedback also works
    alias_resp = client.post(
        "/feedback",
        json={"rating": 4, "helpful": True, "language": "en", "comment": "Useful wizard"},
    )
    assert alias_resp.status_code == 201

    list_resp = client.get("/api/feedback")
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    assert len(items) == 2
    assert items[0]["comment"] == "Useful wizard"
    assert items[1]["scheme_id"] == "rythu-bharosa-pm-kisan"

    # Unknown scheme_id in feedback returns 404
    bad_fb = client.post(
        "/api/feedback",
        json={"scheme_id": "unknown-scheme", "rating": 3, "helpful": False},
    )
    assert bad_fb.status_code == 404
