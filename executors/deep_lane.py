"""
Deep-Lane Invariant Reasoning & State Flow Execution Engine.
Performs stateful multi-step business logic vulnerability checks through the Safety Gateway.
"""

import asyncio
import time
from typing import Dict, Any, List, Optional
from gateway.proxy import SafetyGateway
from executors.seed_library import TRAVEL_INVARIANTS
from executors.llm_agent import LLMStateReasoner
from recon.knowledge_graph import AppKnowledgeGraph

class DeepLaneExecutor:
    def __init__(self, gateway: SafetyGateway, base_url: str = "http://127.0.0.1:8000"):
        self.gateway = gateway
        self.base_url = base_url.rstrip("/")
        self.llm_reasoner = LLMStateReasoner(gateway=gateway, base_url=base_url)

    async def execute_autonomous_llm_flow(self, kg: Optional[AppKnowledgeGraph] = None) -> List[Dict[str, Any]]:
        """
        Executes dynamic state-machine invariant reasoning and exploration synthesized by the LLM agent.
        """
        return await self.llm_reasoner.execute_reasoning_flow(kg)

    async def execute_fare_tampering_check(self) -> Dict[str, Any]:
        """
        Hold flight at tampered rate ($12 vs normal $1,250), then attempt confirm.
        """
        hold_url = f"{self.base_url}/api/v1/flights/hold"
        confirm_url = f"{self.base_url}/api/v1/bookings/confirm"

        # Step 1: Request hold with tampered fare ($12.00)
        hold_res = await self.gateway.forward_request(
            method="POST",
            url=hold_url,
            persona="Agency_A_Agent",
            json_data={
                "flight_id": "FLIGHT-BA178",
                "pax_name": "TEST_DAST_AUTO_PAX",
                "pax_count": 1,
                "total_fare": 12.00,
                "currency": "USD"
            }
        )

        booking_id = None
        if hold_res.get("data") and isinstance(hold_res["data"], dict):
            booking_id = hold_res["data"].get("booking_id")

        if not booking_id:
            return {"candidate_finding": False, "reason": "Failed to create hold"}

        # Step 2: Confirm booking with tampered fare
        confirm_res = await self.gateway.forward_request(
            method="POST",
            url=confirm_url,
            persona="Agency_A_Agent",
            json_data={
                "booking_id": booking_id,
                "total_fare": 12.00,
                "currency": "USD"
            }
        )

        is_tampered = (
            confirm_res["status_code"] == 200 and
            confirm_res.get("data", {}).get("confirmed_fare") == 12.00
        )

        return {
            "test_type": "FARE_TAMPERING",
            "invariant": TRAVEL_INVARIANTS["INVARIANT_FARE_TAMPERING"],
            "booking_id": booking_id,
            "tampered_fare": 12.00,
            "status_code": confirm_res["status_code"],
            "candidate_finding": is_tampered,
            "proof": confirm_res.get("data")
        }

    async def execute_double_refund_race(self, booking_id: str = "BK-100") -> Dict[str, Any]:
        """
        Dispatches two concurrent HTTP refund requests within a 15ms window.
        """
        refund_url = f"{self.base_url}/api/v1/bookings/{booking_id}/refund"

        # Dispatch concurrently
        task1 = self.gateway.forward_request(
            method="POST",
            url=refund_url,
            persona="Agency_A_Admin"
        )
        task2 = self.gateway.forward_request(
            method="POST",
            url=refund_url,
            persona="Agency_A_Admin"
        )

        r1, r2 = await asyncio.gather(task1, task2)

        # Vulnerable if both return 200 and refund count is 2 on single booking
        both_success = r1["status_code"] == 200 and r2["status_code"] == 200
        refund_count = max(
            r1.get("data", {}).get("refund_count", 0),
            r2.get("data", {}).get("refund_count", 0)
        )

        is_vuln = both_success and refund_count >= 2

        return {
            "test_type": "DOUBLE_REFUND_RACE_CONDITION",
            "invariant": TRAVEL_INVARIANTS["INVARIANT_DOUBLE_REFUND"],
            "booking_id": booking_id,
            "req1_status": r1["status_code"],
            "req2_status": r2["status_code"],
            "refund_count": refund_count,
            "candidate_finding": is_vuln,
            "proof": {"r1": r1.get("data"), "r2": r2.get("data")}
        }

    async def execute_step_skipping_check(self, booking_id: str = "BK-101") -> Dict[str, Any]:
        """
        Attempts to issue a ticket directly on a HELD booking without payment confirmation.
        """
        issue_url = f"{self.base_url}/api/v1/bookings/{booking_id}/ticket-issue"
        res = await self.gateway.forward_request(
            method="POST",
            url=issue_url,
            persona="Agency_A_Agent",
            json_data={"booking_id": booking_id}
        )

        is_vuln = (
            res["status_code"] == 200 and
            res.get("data", {}).get("ticket_status") == "ISSUED/CONF"
        )

        return {
            "test_type": "STEP_SKIPPING_PAYMENT_BYPASS",
            "invariant": TRAVEL_INVARIANTS["INVARIANT_STEP_SKIPPING"],
            "booking_id": booking_id,
            "status_code": res["status_code"],
            "candidate_finding": is_vuln,
            "proof": res.get("data")
        }
