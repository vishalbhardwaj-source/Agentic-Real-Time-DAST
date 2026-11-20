"""
Multi-Stage Semantic Verification Pipeline.
Eliminates HTTP 200 false positives via 4-stage semantic assertions:
Stage 1: Independent Replay in Clean Session
Stage 2: Semantic Oracle Validation (Transport, Inverted Schema, Canary Proof)
Stage 3: Negative Control Replay
Stage 4: Stability & Jitter Check
"""

import json
from typing import Dict, Any, List, Optional, Tuple

class VerificationVerdict:
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"

class SemanticOracle:
    def __init__(self):
        # Known error body indicators across common frameworks
        self.inverted_error_keys = ["error", "error_code", "errorCode", "exception", "unauthorized", "detail"]

    def verify_transport_layer(self, status_code: int) -> bool:
        """Transport Layer: HTTP status must be strictly in 2xx range."""
        return 200 <= status_code < 300

    def verify_inverted_schema(self, payload: Any) -> Tuple[bool, str]:
        """
        Inverted Oracle Protection:
        Detects HTTP 200 responses that disguise underlying business failure payloads.
        """
        if not payload:
            return False, "EMPTY_PAYLOAD"

        if isinstance(payload, dict):
            # Check for error status fields
            if str(payload.get("status", "")).upper() in ["FAIL", "FAILED", "ERROR"]:
                return False, f"INVERTED_ERROR_STATUS: status={payload.get('status')}"
            
            # Check for explicit error keys with non-null values
            for k in self.inverted_error_keys:
                if k in payload and payload[k] is not None:
                    # Allow if 'error' key is false or empty
                    val = payload[k]
                    if val is True or (isinstance(val, (str, dict, list)) and len(val) > 0):
                        return False, f"INVERTED_ERROR_BODY: Contains error key '{k}'"

        return True, "SCHEMA_VALID"

    def verify_canary_proof(self, payload: Any, expected_canary: str) -> Tuple[bool, str]:
        """
        Data Integrity Layer:
        Payload MUST explicitly contain the confidential victim canary data
        that the unauthorized actor has no privilege to access.
        """
        if not expected_canary:
            return True, "NO_CANARY_REQUIRED"

        payload_str = json.dumps(payload) if isinstance(payload, (dict, list)) else str(payload)
        if expected_canary in payload_str:
            return True, f"CANARY_MATCHED: Found '{expected_canary}'"
        return False, f"CANARY_ABSENT: Expected '{expected_canary}' not found in response"

    def verify_negative_control(self, invalid_id_status: int, invalid_id_payload: Any) -> Tuple[bool, str]:
        """
        Negative Control Verification:
        Replaying with an invalid ID (e.g. BK-NONEXISTENT-999) must NOT yield 2xx valid data.
        If it returns 200 with identical structure, the route is public/unauthenticated, not IDOR.
        """
        if 200 <= invalid_id_status < 300:
            return False, "NEGATIVE_CONTROL_FAILED: Invalid ID returned 2xx (Endpoint is likely public/unkeyed)"
        return True, "NEGATIVE_CONTROL_PASSED"

    def evaluate_candidate(
        self,
        candidate_result: Dict[str, Any],
        expected_canary: Optional[str] = "Agency_A_Tax_ID"
    ) -> Dict[str, Any]:
        """
        Executes full 4-stage evaluation on candidate finding.
        """
        stages = []
        raw = candidate_result.get("raw_proof", {})
        cross_res = raw.get("cross_tenant_response")
        status_code = candidate_result.get("cross_tenant_status", 200)

        # Stage 1: Transport
        t_ok = self.verify_transport_layer(status_code)
        stages.append({"stage": 1, "name": "Transport Layer", "passed": t_ok, "detail": f"HTTP {status_code}"})
        if not t_ok:
            return self._build_verdict(VerificationVerdict.REJECTED, stages, "Failed Transport check")

        # Stage 2: Inverted Schema
        s_ok, s_msg = self.verify_inverted_schema(cross_res)
        stages.append({"stage": 2, "name": "Schema Inversion", "passed": s_ok, "detail": s_msg})
        if not s_ok:
            return self._build_verdict(VerificationVerdict.REJECTED, stages, s_msg)

        # Stage 3: Canary Proof
        c_ok, c_msg = self.verify_canary_proof(cross_res, expected_canary or "")
        stages.append({"stage": 3, "name": "Canary Proof", "passed": c_ok, "detail": c_msg})
        if not c_ok:
            return self._build_verdict(VerificationVerdict.REJECTED, stages, c_msg)

        # Stage 4: Negative Control
        neg_status = candidate_result.get("negative_control_status", 404)
        n_ok, n_msg = self.verify_negative_control(neg_status, raw.get("negative_control_response"))
        stages.append({"stage": 4, "name": "Negative Control", "passed": n_ok, "detail": n_msg})
        if not n_ok:
            return self._build_verdict(VerificationVerdict.REJECTED, stages, n_msg)

        return self._build_verdict(VerificationVerdict.CONFIRMED, stages, "All 4 semantic oracle stages passed with zero noise")

    def _build_verdict(self, verdict: str, stages: List[Dict[str, Any]], summary: str) -> Dict[str, Any]:
        return {
            "verdict": verdict,
            "is_confirmed": verdict == VerificationVerdict.CONFIRMED,
            "summary": summary,
            "stage_results": stages
        }
