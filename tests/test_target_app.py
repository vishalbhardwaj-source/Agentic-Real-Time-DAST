import pytest
from fastapi.testclient import TestClient
from test_target.app import app, DATABASE

client = TestClient(app)

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_planted_idor():
    # Agency B requesting Agency A's booking
    res = client.get("/api/v1/bookings/BK-100", headers={"Authorization": "Bearer token_agency_b_admin"})
    assert res.status_code == 200
    data = res.json()
    assert "Agency_A_Tax_ID" in data["booking"]["canary_data"]

def test_negative_control_404():
    # Non-existent ID returns 404
    res = client.get("/api/v1/bookings/BK-NONEXISTENT-999", headers={"Authorization": "Bearer token_agency_b_admin"})
    assert res.status_code == 404

def test_fare_tampering():
    res = client.post("/api/v1/flights/hold", json={
        "flight_id": "FL-777",
        "pax_name": "Test Passenger",
        "pax_count": 1,
        "total_fare": 12.00 # tampered from $1200
    }, headers={"Authorization": "Bearer token_agency_a_agent"})
    assert res.status_code == 200
    assert res.json()["hold_fare"] == 12.00

def test_inverted_200_error_endpoint_live():
    # Calling invoice endpoint returns HTTP 200 but masked error body
    res = client.get("/api/v1/invoices/INV-999", headers={"Authorization": "Bearer token_agency_b_admin"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "FAIL"
    assert data["error"] == "UNAUTHORIZED_TENANT_ACCESS"
