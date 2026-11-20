"""
Contextual Business Severity Scoring & Root-Cause Deduplication Engine.
Calculates risk based on financial reach and multi-tenant impact rather than generic CVSS numbers.
"""

from typing import Dict, Any, List, Set

class SeverityEngine:
    @staticmethod
    def calculate_severity(
        technical_impact: str, # "HIGH", "MED", "LOW"
        financial_reach: bool, # True if mutates wallet/payment/fare
        cross_tenant: bool,    # True if breaches tenant boundaries
        auth_required: bool    # True if attacker must have valid auth token
    ) -> str:
        """
        Severity = f(Technical Impact, Financial Reach, Cross-Tenant Scope, Auth Required)
        """
        if cross_tenant or (financial_reach and not auth_required):
            return "CRITICAL"
        if financial_reach or technical_impact == "HIGH":
            return "HIGH"
        if technical_impact == "MED":
            return "MEDIUM"
        return "LOW"

    @staticmethod
    def deduplicate_findings(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicates candidate findings sharing identical root parent routes or invariant types.
        """
        deduped: Dict[str, Dict[str, Any]] = {}

        for f in findings:
            route = f.get("endpoint", "")
            # Derive parent group (e.g. /api/v1/bookings)
            parts = [p for p in route.split("/") if not p.startswith("{") and p]
            parent_key = "/" + "/".join(parts) if parts else route
            group_key = f"{f.get('type')}:{parent_key}"

            if group_key not in deduped:
                f_copy = dict(f)
                f_copy["affected_endpoints"] = [route]
                deduped[group_key] = f_copy
            else:
                existing = deduped[group_key]
                if route not in existing["affected_endpoints"]:
                    existing["affected_endpoints"].append(route)

        return list(deduped.values())
