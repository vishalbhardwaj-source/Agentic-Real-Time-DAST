"""
Automated Retest Loop Agent.
Executes auto-close verification upon CI/CD fix-deployed webhook triggers.
"""

from typing import Dict, Any, List, Optional
from gateway.proxy import SafetyGateway
from verifier.semantic_oracle import SemanticOracle

class RetestAgent:
    def __init__(self, gateway: SafetyGateway):
        self.gateway = gateway
        self.oracle = SemanticOracle()

    async def retest_finding(self, finding: Dict[str, Any]) -> Dict[str, Any]:
        """
        Replays finding verification proof sequence to check if patch has succeeded.
        """
        endpoint = finding.get("endpoint", "")
        test_id = finding.get("test_id", "BK-100")
        target_path = endpoint.replace("{bookingId}", test_id).replace("{id}", test_id)
        
        # Re-run unauthorized cross-tenant request
        url = f"http://127.0.0.1:8000{target_path}"
        res = await self.gateway.forward_request(
            method="GET",
            url=url,
            persona="Agency_B_Admin"
        )

        # Evaluate if finding is still reproducible
        is_fixed = res["status_code"] in [401, 403, 404]
        
        status = "RESOLVED" if is_fixed else "STILL_OPEN (REGRESSION)"
        
        return {
            "finding_id": finding.get("id"),
            "endpoint": endpoint,
            "retest_status": status,
            "is_resolved": is_fixed,
            "http_status_observed": res["status_code"],
            "resolution_summary": (
                "Vulnerability verified as RESOLVED. Access denied by upstream patch."
                if is_fixed else
                "REGRESSION: Flaw is STILL_OPEN after deployment."
            )
        }
