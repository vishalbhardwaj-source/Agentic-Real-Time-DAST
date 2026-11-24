"""
Deterministic Fast-Lane Security Execution Engine (< 20 seconds).
Runs pre-compiled differential security tests against target routes through the Safety Gateway.
"""

import time
from typing import Dict, Any, List, Optional
from gateway.proxy import SafetyGateway
from executors.seed_library import TRAVEL_INVARIANTS

class FastLaneExecutor:
    def __init__(self, gateway: SafetyGateway, base_url: str = "http://127.0.0.1:8000"):
        self.gateway = gateway
        self.base_url = base_url.rstrip("/")

    async def execute_two_tenant_idor(
        self,
        endpoint_template: str,
        test_id: str = "BK-100",
        expected_canary: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Fast-Lane IDOR Check:
        1. Query victim resource with legitimate owner (Agency_A_Agent)
        2. Query same resource with unauthorized tenant (Agency_B_Admin)
        3. Query with invalid non-existent ID (Negative control seed)
        """
        target_path = endpoint_template.replace("{bookingId}", test_id).replace("{id}", test_id)
        url = f"{self.base_url}{target_path}"
        start_time = time.time()

        # Step 1: Legitimate Owner Request
        owner_res = await self.gateway.forward_request(
            method="GET",
            url=url,
            persona="Agency_A_Agent"
        )

        # Dynamically extract confidential canary from owner response if not explicitly provided
        dynamic_canary = expected_canary
        if not dynamic_canary and isinstance(owner_res.get("data"), dict):
            booking_obj = owner_res["data"].get("booking", {})
            if isinstance(booking_obj, dict):
                dynamic_canary = booking_obj.get("canary_data")

        # Step 2: Unauthorized Cross-Agency Tenant Request
        cross_tenant_res = await self.gateway.forward_request(
            method="GET",
            url=url,
            persona="Agency_B_Admin"
        )

        # Step 3: Negative Control Non-Existent ID
        neg_path = endpoint_template.replace("{bookingId}", "BK-NONEXISTENT-999").replace("{id}", "999999")
        neg_res = await self.gateway.forward_request(
            method="GET",
            url=f"{self.base_url}{neg_path}",
            persona="Agency_B_Admin"
        )

        elapsed = time.time() - start_time

        is_candidate_finding = (
            cross_tenant_res["status_code"] == 200 and
            not cross_tenant_res["blocked"]
        )

        return {
            "test_type": "TWO_TENANT_IDOR",
            "invariant": TRAVEL_INVARIANTS["INVARIANT_BOLA_IDOR"],
            "endpoint": endpoint_template,
            "target_url": url,
            "elapsed_seconds": round(elapsed, 3),
            "owner_status": owner_res["status_code"],
            "cross_tenant_status": cross_tenant_res["status_code"],
            "negative_control_status": neg_res["status_code"],
            "candidate_finding": is_candidate_finding,
            "extracted_canary": dynamic_canary,
            "raw_proof": {
                "owner_response": owner_res.get("data"),
                "cross_tenant_response": cross_tenant_res.get("data"),
                "negative_control_response": neg_res.get("data")
            }
        }

    async def execute_missing_auth(self, endpoint_path: str) -> Dict[str, Any]:
        """
        Replays request without credentials to verify authentication enforcement.
        """
        url = f"{self.base_url}{endpoint_path}"
        res = await self.gateway.forward_request(
            method="GET",
            url=url,
            persona="Unauthenticated"
        )
        is_vuln = res["status_code"] == 200 and not res["blocked"]
        return {
            "test_type": "MISSING_AUTHENTICATION",
            "target_url": url,
            "status_code": res["status_code"],
            "is_vulnerable": is_vuln,
            "candidate_finding": is_vuln
        }

    async def execute_subagent_bfla(self, endpoint_path: str, method: str = "POST", json_data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Verifies if a low-privilege sub-agent can execute administrative functions (BFLA).
        """
        url = f"{self.base_url}{endpoint_path}"
        res = await self.gateway.forward_request(
            method=method,
            url=url,
            persona="Agency_A_SubAgent",
            json_data=json_data or {"amount": 500.0}
        )
        is_vuln = res["status_code"] == 200 and not res["blocked"]
        return {
            "test_type": "BFLA_SUBAGENT_ESCALATION",
            "invariant": TRAVEL_INVARIANTS["INVARIANT_BFLA_ESCALATION"],
            "target_url": url,
            "status_code": res["status_code"],
            "is_vulnerable": is_vuln,
            "candidate_finding": is_vuln,
            "response": res.get("data")
        }
