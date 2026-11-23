"""
Unit and integration tests for Persistence & Historical Metrics Store.
"""

import os
import time
import pytest
from storage.db import DatabaseManager

@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_voyage.db"
    return DatabaseManager(db_path=str(db_file))

def test_database_initialization(temp_db):
    assert os.path.exists(temp_db.db_path)

def test_record_and_query_execution_run(temp_db):
    run_data = {
        "run_id": "test-run-001",
        "event_id": "DEPLOY-TEST-1",
        "fast_lane_elapsed_sec": 0.45,
        "deep_lane_elapsed_sec": 1.20,
        "total_elapsed_sec": 1.65,
        "candidate_count": 3,
        "confirmed_count": 2,
        "confirmed_findings": [
            {
                "id": "FINDING-TEST-001",
                "type": "Cross-Agency BOLA/IDOR",
                "title": "Unauthorized Leak",
                "endpoint": "/api/v1/bookings/{bookingId}",
                "severity": "CRITICAL",
                "test_id": "BK-100",
                "oracle_proof": {"verdict": "CONFIRMED"}
            }
        ]
    }

    temp_db.record_execution_run(run_data)
    runs = temp_db.get_recent_runs()
    assert len(runs) == 1
    assert runs[0]["run_id"] == "test-run-001"
    assert runs[0]["confirmed_count"] == 2

    findings = temp_db.get_all_findings()
    assert len(findings) == 1
    assert findings[0]["finding_id"] == "FINDING-TEST-001"
    assert findings[0]["status"] == "CONFIRMED"

    # Test status update
    temp_db.update_finding_status("FINDING-TEST-001", "RESOLVED")
    findings_updated = temp_db.get_all_findings()
    assert findings_updated[0]["status"] == "RESOLVED"
    assert findings_updated[0]["resolved_at"] is not None

def test_record_audit_events_and_metrics(temp_db):
    temp_db.record_audit_event({
        "event_id": "audit-001",
        "timestamp": time.time(),
        "verdict": "FORWARDED",
        "method": "GET",
        "url": "http://127.0.0.1:8000/api/v1/bookings/BK-100",
        "status_code": 200,
        "latency_ms": 12.5,
        "persona": "Agency_A_Agent"
    })

    events = temp_db.get_recent_audit_events()
    assert len(events) == 1
    assert events[0]["verdict"] == "FORWARDED"

    # Check metrics aggregation
    metrics = temp_db.get_historical_metrics()
    assert metrics["audit_verdicts"].get("FORWARDED") == 1
