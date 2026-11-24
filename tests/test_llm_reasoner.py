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
async def test_llm_state_reasoner_dynamic_graph_execution():
    transport = httpx.ASGITransport(app=target_app)
    client = httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000")
    gw = SafetyGateway(forward_client=client)

    # 1. Build knowledge graph with specific nodes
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
    
    # Verify candidate findings produced from dynamic graph
    step_skip_finding = next((h for h in hypotheses_results if h["vulnerability_type"] == "State-Skipping Payment Bypass"), None)
    assert step_skip_finding is not None
    assert step_skip_finding["candidate_finding"] is True
    assert step_skip_finding["source"] == "GRAPH_FLOW_PRECEDENCE"

@pytest.mark.anyio
async def test_llm_state_reasoner_external_llm_parser():
    transport = httpx.ASGITransport(app=target_app)
    client = httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000")
    gw = SafetyGateway(forward_client=client)

    reasoner = LLMStateReasoner(gateway=gw, base_url="http://127.0.0.1:8000")
    
    # Simulate valid external LLM response
    mock_llm_json = """{
      "hypotheses": [
        {
          "hypothesis_id": "MOCK-LLM-01",
          "vulnerability_type": "State-Skipping Payment Bypass",
          "rationale": "Direct transition allowed without hold confirmation",
          "steps": [
            {
              "step_name": "direct_issue",
              "method": "POST",
              "endpoint": "/api/v1/bookings/BK-101/ticket-issue",
              "persona": "Agency_A_Agent",
              "json_data": {"booking_id": "BK-101"},
              "expected_status": 200,
              "check_field": "ticket_status",
              "check_value": "ISSUED/CONF"
            }
          ]
        }
      ]
    }"""
    
    parsed = reasoner._parse_llm_response(mock_llm_json)
    assert parsed is not None
    assert len(parsed) == 1
    assert parsed[0]["hypothesis_id"] == "MOCK-LLM-01"
    assert parsed[0]["source"] == "LLM_EXTERNAL"

    # Execute parsed plan through gateway
    results = []
    for step in parsed[0]["steps"]:
        res = await gw.forward_request(
            method=step["method"],
            url=f"http://127.0.0.1:8000{step['endpoint']}",
            persona=step["persona"],
            json_data=step["json_data"]
        )
        assert step["invariant_violation_check"](res) is True
