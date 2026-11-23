import pytest
from fastapi.testclient import TestClient
from dashboard.server import dashboard_app

client = TestClient(dashboard_app)

def test_dashboard_index_html():
    res = client.get("/")
    assert res.status_code == 200
    assert "Agentic Real-Time DAST" in res.text
    assert "VoyageHack 4.0" in res.text

def test_dashboard_stats():
    res = client.get("/api/dashboard/stats")
    assert res.status_code == 200
    data = res.json()
    assert "fast_lane_latency" in data
    assert data["gateway_status"] == "ACTIVE_DEFAULT_DENY"

def test_dashboard_trigger_deploy():
    res = client.post("/api/dashboard/trigger-deploy")
    assert res.status_code == 200
    data = res.json()
    assert data["fast_lane_passed_under_20s"] is True
    assert data["confirmed_count"] >= 1

def test_dashboard_sarif_export():
    res = client.get("/api/dashboard/export/sarif")
    assert res.status_code == 200
    sarif = res.json()
    assert sarif["version"] == "2.1.0"

def test_dashboard_openapi_export():
    res = client.get("/api/dashboard/export/openapi")
    assert res.status_code == 200
    oas = res.json()
    assert oas["openapi"] == "3.1.0"

def test_dashboard_historical_metrics():
    res = client.get("/api/dashboard/metrics/historical")
    assert res.status_code == 200
    data = res.json()
    assert "total_execution_runs" in data
    assert "findings_by_severity" in data

def test_dashboard_runs():
    res = client.get("/api/dashboard/runs")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
