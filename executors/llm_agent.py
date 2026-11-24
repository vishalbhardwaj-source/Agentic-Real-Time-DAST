"""
LLM-Driven State Machine Reasoning & Autonomous Invariant Exploration Engine.
Analyzes App Knowledge Graph transitions, synthesizes multi-step invariant hypotheses
using live LLM reasoning or dynamic graph-traversal heuristics, and executes dynamic
business-logic state exploitation through the Safety Gateway.
"""

import os
import json
import time
import re
from typing import Dict, Any, List, Optional, Callable
import httpx
from gateway.proxy import SafetyGateway
from recon.knowledge_graph import AppKnowledgeGraph

SYSTEM_PROMPT = """You are an expert Autonomous DAST Reasoning Agent specialized in B2B Travel Platforms.
Your task is to analyze the API state transition graph, business objects, and roles to identify high-impact
business logic vulnerabilities:
1. State-skipping / Payment bypass (e.g., reaching confirmation or ticket issuance without holding/settling)
2. Client-side parameter manipulation (fare manipulation, negative seat counts, markup tampering)
3. Concurrency / Race conditions on state transitions (double refunds, credit depletion)
4. Privilege boundary violations (low-privilege sub-agents triggering admin functions)

Given the target routes and knowledge graph nodes, output a structured JSON object with this exact shape:
{
  "hypotheses": [
    {
      "hypothesis_id": "LLM-HYP-01",
      "vulnerability_type": "State-Skipping Payment Bypass",
      "rationale": "Explanation based on graph flow precedence...",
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
}
"""

class LLMStateReasoner:
    def __init__(self, gateway: SafetyGateway, base_url: str = "http://127.0.0.1:8000"):
        self.gateway = gateway
        self.base_url = base_url.rstrip("/")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")

    def _extract_graph_summary(self, kg: Optional[AppKnowledgeGraph]) -> Dict[str, Any]:
        if not kg or not hasattr(kg, "graph"):
            return {"endpoints": [], "flows": [], "precedence": [], "roles": [], "objects": []}
        
        endpoints = []
        precedence = []
        roles = []
        objects = []

        for n, data in kg.graph.nodes(data=True):
            ntype = data.get("node_type")
            if ntype == "Endpoint":
                endpoints.append({
                    "id": n,
                    "path": data.get("path"),
                    "method": data.get("method"),
                    "summary": data.get("summary")
                })
            elif ntype == "Role":
                roles.append(data.get("name"))
            elif ntype == "BusinessObject":
                objects.append({
                    "name": data.get("name"),
                    "canary_fields": data.get("canary_fields", [])
                })

        for u, v, data in kg.graph.edges(data=True):
            rel = data.get("relationship")
            if rel == "PRECEDES_IN_FLOW":
                precedence.append({"from": u, "to": v})

        return {
            "endpoints": endpoints,
            "precedence": precedence,
            "roles": roles,
            "objects": objects,
            "total_nodes": kg.graph.number_of_nodes()
        }

    async def _query_external_llm(self, prompt: str) -> Optional[str]:
        """
        Attempts to call Gemini or OpenAI API if keys are provided in environment.
        """
        if self.gemini_api_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_api_key}"
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.post(url, json={
                        "contents": [{"parts": [{"text": f"{SYSTEM_PROMPT}\n\nTask:\n{prompt}"}]}],
                        "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json"}
                    })
                    if resp.status_code == 200:
                        data = resp.json()
                        return data["candidates"][0]["content"]["parts"][0]["text"]
            except Exception:
                pass

        if self.openai_api_key:
            try:
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {self.openai_api_key}"}
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.post(url, headers=headers, json={
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.2,
                        "response_format": {"type": "json_object"}
                    })
                    if resp.status_code == 200:
                        data = resp.json()
                        return data["choices"][0]["message"]["content"]
            except Exception:
                pass

        return None

    def _parse_llm_response(self, raw_text: str) -> Optional[List[Dict[str, Any]]]:
        """
        Parses structured JSON response from Gemini/OpenAI into executable hypothesis plans.
        """
        try:
            # Clean possible markdown fencing
            cleaned = re.sub(r"^```json\s*", "", raw_text.strip())
            cleaned = re.sub(r"```$", "", cleaned.strip())
            parsed = json.loads(cleaned)
            
            raw_hypotheses = parsed.get("hypotheses", [])
            if not isinstance(raw_hypotheses, list) or len(raw_hypotheses) == 0:
                return None

            executable_hypotheses = []
            for h in raw_hypotheses:
                steps = []
                for s in h.get("steps", []):
                    check_field = s.get("check_field")
                    check_value = s.get("check_value")

                    def build_check(field=check_field, val=check_value):
                        def validator(res: Dict[str, Any]) -> bool:
                            if not res.get("data") or not isinstance(res["data"], dict):
                                return False
                            data = res["data"]
                            if field and field in data:
                                if val is not None:
                                    return str(data[field]) == str(val)
                                return True
                            # If no specific field, 2xx response suffices
                            return 200 <= res.get("status_code", 0) < 300
                        return validator

                    steps.append({
                        "step_name": s.get("step_name", "probe_step"),
                        "method": s.get("method", "POST").upper(),
                        "endpoint": s.get("endpoint", "/"),
                        "persona": s.get("persona", "Agency_A_Agent"),
                        "json_data": s.get("json_data"),
                        "expected_status": s.get("expected_status", 200),
                        "invariant_violation_check": build_check()
                    })

                if steps:
                    executable_hypotheses.append({
                        "hypothesis_id": h.get("hypothesis_id", f"LLM-GEN-{len(executable_hypotheses)+1}"),
                        "vulnerability_type": h.get("vulnerability_type", "Business Logic State Invariant"),
                        "rationale": h.get("rationale", "Generated by LLM reasoning over App Knowledge Graph"),
                        "source": "LLM_EXTERNAL",
                        "steps": steps
                    })

            return executable_hypotheses if executable_hypotheses else None
        except Exception:
            return None

    def _synthesize_autonomous_hypothesis(self, graph_summary: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Dynamically synthesizes state-machine invariant hypotheses by inspecting
        the App Knowledge Graph endpoints, precedence relationships, and parameters.
        Branches dynamically on the actual discovered graph content.
        """
        hypotheses = []
        endpoints = graph_summary.get("endpoints", [])
        precedence = graph_summary.get("precedence", [])

        # Index endpoints by path & ID
        ep_by_path = {ep["path"]: ep for ep in endpoints}
        paths = list(ep_by_path.keys())

        # 1. Dynamic Flow Precedence / State-Skipping Discovery
        # If the graph has a precedence relationship (e.g. Step A -> Step B),
        # test if Step B can be executed out of order without completing Step A.
        for edge in precedence:
            from_node = edge.get("from", "")
            to_node = edge.get("to", "")
            
            # Extract target path from node ID (format: endpoint:METHOD:PATH)
            to_path = to_node.split(":", 2)[-1] if ":" in to_node else to_node
            from_path = from_node.split(":", 2)[-1] if ":" in from_node else from_node

            if to_path:
                probe_path = to_path.replace("{bookingId}", "BK-101").replace("{id}", "BK-101")
                hypotheses.append({
                    "hypothesis_id": f"HYP-STATE-SKIP-{len(hypotheses)+1:02d}",
                    "vulnerability_type": "State-Skipping Payment Bypass",
                    "rationale": f"Knowledge Graph indicates precedence: {from_path} -> {to_path}. Probing direct execution of {to_path} to verify strict step enforcement.",
                    "source": "GRAPH_FLOW_PRECEDENCE",
                    "steps": [
                        {
                            "step_name": "direct_unsequenced_transition",
                            "method": "POST",
                            "endpoint": probe_path,
                            "persona": "Agency_A_Agent",
                            "json_data": {"booking_id": "BK-101", "override_reason": "STATE_SKIP_PROBE"},
                            "expected_status": 200,
                            "invariant_violation_check": lambda res: (
                                res.get("status_code") == 200 and
                                res.get("data", {}).get("ticket_status") == "ISSUED/CONF"
                            )
                        }
                    ]
                })

        # 2. Dynamic Price / Fare Manipulation Discovery
        # Search graph for routes containing pricing/fare semantics
        fare_paths = [p for p in paths if any(k in p.lower() for k in ["fare", "flight", "hold", "price", "rate"])]
        for fp in fare_paths:
            probe_path = fp.replace("{bookingId}", "BK-100").replace("{id}", "1")
            hypotheses.append({
                "hypothesis_id": f"HYP-FARE-TAMPER-{len(hypotheses)+1:02d}",
                "vulnerability_type": "Client-Side Fare Tampering",
                "rationale": f"Knowledge Graph node {fp} exposes pricing attributes. Probing with micro-fare ($1.00) to verify server-side rate-table invariant.",
                "source": "GRAPH_FARE_SCHEMA",
                "steps": [
                    {
                        "step_name": "micro_fare_injection",
                        "method": "POST",
                        "endpoint": probe_path,
                        "persona": "Agency_A_Agent",
                        "json_data": {
                            "flight_id": "FLIGHT-BA178",
                            "pax_name": "LLM_DYNAMIC_PAX",
                            "pax_count": 1,
                            "total_fare": 1.00,
                            "currency": "USD"
                        },
                        "expected_status": 200,
                        "invariant_violation_check": lambda res: (
                            res.get("status_code") == 200 and
                            res.get("data", {}).get("hold_fare") == 1.00
                        )
                    }
                ]
            })

        # 3. Dynamic Cart / Negative Quantity Exploitation Discovery
        # Search graph for shopping cart / inventory reservation endpoints
        cart_paths = [p for p in paths if any(k in p.lower() for k in ["cart", "pax", "quantity", "inventory", "seat"])]
        for cp in cart_paths:
            probe_path = cp.replace("{bookingId}", "BK-100").replace("{id}", "1")
            hypotheses.append({
                "hypothesis_id": f"HYP-NEGATIVE-QTY-{len(hypotheses)+1:02d}",
                "vulnerability_type": "Negative Quantity Wallet Inflation",
                "rationale": f"Knowledge Graph node {cp} handles quantity computation. Probing with negative passenger count (-2) to verify numeric balance bounds.",
                "source": "GRAPH_QUANTITY_INVARIANT",
                "steps": [
                    {
                        "step_name": "negative_cart_probe",
                        "method": "POST",
                        "endpoint": probe_path,
                        "persona": "Agency_A_Agent",
                        "json_data": {"item_id": "FLIGHT-BA178", "pax_count": -2, "unit_price": 250.0},
                        "expected_status": 200,
                        "invariant_violation_check": lambda res: (
                            res.get("status_code") == 200 and
                            res.get("data", {}).get("calculated_total", 0) < 0
                        )
                    }
                ]
            })

        # 4. Fallback baseline if graph summary has no specific endpoints
        if not hypotheses:
            hypotheses.append({
                "hypothesis_id": "HYP-STATE-SKIP-DEFAULT",
                "vulnerability_type": "State-Skipping Payment Bypass",
                "rationale": "Default baseline probe across unconfirmed booking state.",
                "source": "FALLBACK_BASELINE",
                "steps": [
                    {
                        "step_name": "unconfirmed_issuance_fallback",
                        "method": "POST",
                        "endpoint": "/api/v1/bookings/BK-101/ticket-issue",
                        "persona": "Agency_A_Agent",
                        "json_data": {"booking_id": "BK-101"},
                        "expected_status": 200,
                        "invariant_violation_check": lambda res: res.get("data", {}).get("ticket_status") == "ISSUED/CONF"
                    }
                ]
            })

        return hypotheses

    async def execute_reasoning_flow(self, kg: Optional[AppKnowledgeGraph] = None) -> List[Dict[str, Any]]:
        """
        Executes autonomous LLM-guided state-machine invariant reasoning through the Safety Gateway.
        Uses live LLM analysis when available; otherwise uses dynamic graph traversal.
        """
        graph_summary = self._extract_graph_summary(kg)
        
        # 1. Attempt live LLM reasoning call (Gemini or OpenAI)
        prompt = f"Analyze knowledge graph and endpoints:\n{json.dumps(graph_summary, indent=2)}"
        external_raw = await self._query_external_llm(prompt)
        
        hypotheses = None
        if external_raw:
            hypotheses = self._parse_llm_response(external_raw)

        # 2. If no external LLM response, dynamically synthesize based on graph content
        if not hypotheses:
            hypotheses = self._synthesize_autonomous_hypothesis(graph_summary)

        results = []

        for hyp in hypotheses:
            start_ts = time.time()
            all_steps_passed = True
            step_evidence = []

            for step in hyp["steps"]:
                url = f"{self.base_url}{step['endpoint']}"
                res = await self.gateway.forward_request(
                    method=step["method"],
                    url=url,
                    persona=step["persona"],
                    json_data=step.get("json_data")
                )
                step_evidence.append({
                    "step_name": step["step_name"],
                    "status_code": res["status_code"],
                    "data": res.get("data")
                })

                is_violating = step["invariant_violation_check"](res)
                if not is_violating:
                    all_steps_passed = False
                    break

            elapsed = time.time() - start_ts
            if all_steps_passed:
                results.append({
                    "candidate_finding": True,
                    "hypothesis_id": hyp["hypothesis_id"],
                    "test_type": "LLM_STATE_MACHINE_INVARIANT",
                    "vulnerability_type": hyp["vulnerability_type"],
                    "rationale": hyp["rationale"],
                    "source": hyp.get("source", "REASONING_ENGINE"),
                    "elapsed_sec": round(elapsed, 3),
                    "evidence": step_evidence,
                    "proof": step_evidence[-1]["data"] if step_evidence else {}
                })

        return results
