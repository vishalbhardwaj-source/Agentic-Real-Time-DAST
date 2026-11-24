import pytest
from verifier.semantic_oracle import SemanticOracle, VerificationVerdict
from verifier.severity_engine import SeverityEngine
from verifier.sarif_exporter import SarifExporter

def test_semantic_oracle_confirm_valid_idor():
    oracle = SemanticOracle()
    candidate = {
        "cross_tenant_status": 200,
        "negative_control_status": 404,
        "raw_proof": {
            "cross_tenant_response": {
                "status": "SUCCESS",
                "booking": {
                    "booking_id": "BK-100",
                    "canary_data": "Agency_A_Tax_ID: TAX-US-AGENCY-A-778899"
                }
            },
            "negative_control_response": {"detail": "Not found"}
        }
    }
    verdict = oracle.evaluate_candidate(candidate, expected_canary="Agency_A_Tax_ID")
    assert verdict["is_confirmed"] is True
    assert verdict["verdict"] == VerificationVerdict.CONFIRMED

def test_semantic_oracle_reject_inverted_schema():
    oracle = SemanticOracle()
    # HTTP 200 returned, but payload contains status: FAIL
    candidate = {
        "cross_tenant_status": 200,
        "negative_control_status": 404,
        "raw_proof": {
            "cross_tenant_response": {
                "status": "FAIL",
                "error": "Unauthorized cross-tenant request"
            }
        }
    }
    verdict = oracle.evaluate_candidate(candidate)
    assert verdict["is_confirmed"] is False
    assert "INVERTED_ERROR" in verdict["summary"]

def test_semantic_oracle_rejects_live_target_app_inverted_endpoint():
    from fastapi.testclient import TestClient
    from test_target.app import app
    client = TestClient(app)
    
    # Query the live practice target app inverted endpoint
    resp = client.get("/api/v1/invoices/INV-999", headers={"Authorization": "Bearer token_agency_b_admin"})
    assert resp.status_code == 200 # App returned HTTP 200!
    
    oracle = SemanticOracle()
    candidate = {
        "cross_tenant_status": resp.status_code,
        "negative_control_status": 404,
        "raw_proof": {
            "cross_tenant_response": resp.json()
        }
    }
    verdict = oracle.evaluate_candidate(candidate)
    assert verdict["is_confirmed"] is False
    assert verdict["verdict"] == VerificationVerdict.REJECTED
    assert "INVERTED_ERROR" in verdict["summary"]

def test_semantic_oracle_reject_failed_negative_control():
    oracle = SemanticOracle()
    # Endpoint returns 200 for invalid ID (public unkeyed endpoint)
    candidate = {
        "cross_tenant_status": 200,
        "negative_control_status": 200,
        "raw_proof": {
            "cross_tenant_response": {"data": "public-item", "Agency_A_Tax_ID": "present"},
            "negative_control_response": {"data": "public-item"}
        }
    }
    verdict = oracle.evaluate_candidate(candidate, expected_canary="Agency_A_Tax_ID")
    assert verdict["is_confirmed"] is False
    assert "NEGATIVE_CONTROL_FAILED" in verdict["summary"]

def test_severity_scoring():
    sev_crit = SeverityEngine.calculate_severity("HIGH", financial_reach=True, cross_tenant=True, auth_required=True)
    assert sev_crit == "CRITICAL"
    
    sev_high = SeverityEngine.calculate_severity("HIGH", financial_reach=True, cross_tenant=False, auth_required=True)
    assert sev_high == "HIGH"

def test_sarif_export():
    findings = [
        {
            "id": "FINDING-IDOR-001",
            "type": "Cross-Agency BOLA/IDOR",
            "title": "BOLA on /api/v1/bookings",
            "severity": "CRITICAL",
            "endpoint": "/api/v1/bookings/{bookingId}",
            "description": "Agency B can read Agency A confidential PNR data."
        }
    ]
    sarif = SarifExporter.export_sarif(findings)
    assert sarif["version"] == "2.1.0"
    assert len(sarif["runs"][0]["results"]) == 1
    assert sarif["runs"][0]["results"][0]["level"] == "error"
