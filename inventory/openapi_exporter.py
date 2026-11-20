"""
OpenAPI 3.1 Specification Generator with x-dast-* Security Metadata Extensions.
Converts inferred inventory and verification postures into standard OAS 3.1 YAML/JSON.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import yaml
import json

class OpenAPIExporter:
    def __init__(self, title: str = "Voyage Inferred Application Surface", version: str = "2.4.0"):
        self.title = title
        self.version = version

    def generate_spec(
        self,
        inventory: Dict[str, Dict[str, Any]],
        findings_map: Optional[Dict[str, List[Dict[str, Any]]]] = None
    ) -> Dict[str, Any]:
        """
        Builds OpenAPI 3.1 document with x-dast-* custom vendor extensions.
        """
        findings_map = findings_map or {}
        now_iso = datetime.now(timezone.utc).isoformat()

        spec: Dict[str, Any] = {
            "openapi": "3.1.0",
            "info": {
                "title": self.title,
                "version": self.version,
                "x-dast-generated-at": now_iso,
                "description": "Dynamically inferred API surface with real-time DAST security posture."
            },
            "paths": {}
        }

        for route, meta in inventory.items():
            findings = findings_map.get(route, meta.get("findings", []))
            posture = "VULNERABLE" if findings else meta.get("security_posture", "CLEAN")

            # Determine primary HTTP method (default to GET)
            method = "get"
            if any(k in route.lower() for k in ["topup", "confirm", "hold", "refund", "cart", "ticket-issue", "cancel"]):
                method = "post"
            elif "override" in route.lower():
                method = "put"

            spec["paths"][route] = {
                method: {
                    "summary": f"Inferred endpoint: {route}",
                    "x-dast-inventory-classification": meta.get("classification", "active"),
                    "x-dast-last-seen-traffic": meta.get("last_seen_traffic"),
                    "x-dast-tested-roles": meta.get("tested_roles", ["unauthenticated"]),
                    "x-dast-security-posture": posture,
                    "x-dast-findings-summary": [
                        {
                            "id": f.get("id"),
                            "type": f.get("type"),
                            "severity": f.get("severity"),
                            "audit_ref": f.get("audit_ref")
                        } for f in findings
                    ],
                    "responses": {
                        "200": {
                            "description": "Successful inferred response"
                        }
                    }
                }
            }

        return spec

    def export_yaml(self, spec: Dict[str, Any]) -> str:
        return yaml.dump(spec, sort_keys=False)

    def export_json(self, spec: Dict[str, Any]) -> str:
        return json.dumps(spec, indent=2)
