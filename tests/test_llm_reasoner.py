"""
Unit and integration tests for LLM State Reasoner & Deep-Lane Invariant Synthesizer.
"""

import pytest
import httpx
from gateway.proxy import SafetyGateway
from executors.llm_agent import LLMStateReasoner
from recon.knowledge_graph import AppKnowledgeGraph
from test_target.app import app as target_app

@pytest.mark.anyio
async def test_llm_state_reasoner_execution():
    transport = httpx.ASGITransport(app=target_app)
    client = httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000")
    gw = SafetyGateway(forward_client=client)

    kg = AppKnowledgeGraph()
    kg.add_business_object("Booking", canary_fields=["Agency_A_Tax_ID"])
    ep_hold = kg.add_endpoint("/api/v1/flights/hold", "POST", "Create flight hold")
    ep_confirm = kg.add_endpoint("/api/v1/bookings/confirm", "POST", "Confirm hold into booking")
    ep_issue = kg.add_endpoint("/api/v1/bookings/{bookingId}/ticket-issue", "POST", "Issue ticket")
    kg.link_flow_precedence(ep_confirm, ep_issue)

    reasoner = LLMStateReasoner(gateway=gw, base_url="http://127.0.0.1:8000")
    hypotheses_results = await reasoner.execute_reasoning_flow(kg)

    assert isinstance(hypotheses_results, list)
    assert len(hypotheses_results) > 0
    
    # Verify candidate findings produced
    step_skip_finding = next((h for h in hypotheses_results if h["hypothesis_id"] == "HYP-STATE-SKIP-01"), None)
    assert step_skip_finding is not None
    assert step_skip_finding["candidate_finding"] is True
    assert step_skip_finding["vulnerability_type"] == "State-Skipping Payment Bypass"
