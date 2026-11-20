"""
SARIF v2.1.0 Exporter.
Converts confirmed semantic findings into official OASIS SARIF v2.1.0 format
for direct integration into developer CI/CD security tabs and Jira.
"""

from typing import List, Dict, Any
import json

class SarifExporter:
    @staticmethod
    def export_sarif(findings: List[Dict[str, Any]], run_id: str = "run-001") -> Dict[str, Any]:
        rules = []
        results = []
        rule_indices: Dict[str, int] = {}

        for finding in findings:
            rule_id = finding.get("type", "TRAVEL_LOGIC_FLAW").replace(" ", "_").upper()
            if rule_id not in rule_indices:
                rule_idx = len(rules)
                rule_indices[rule_id] = rule_idx
                rules.append({
                    "id": rule_id,
                    "name": finding.get("type", "Travel Flaw"),
                    "shortDescription": {
                        "text": finding.get("title", finding.get("type"))
                    },
                    "defaultConfiguration": {
                        "level": "error" if finding.get("severity") in ["CRITICAL", "HIGH"] else "warning"
                    }
                })

            results.append({
                "ruleId": rule_id,
                "ruleIndex": rule_indices[rule_id],
                "level": "error" if finding.get("severity") in ["CRITICAL", "HIGH"] else "warning",
                "message": {
                    "text": finding.get("description", "Semantic vulnerability confirmed with multi-stage oracle proof.")
                },
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {
                                "uri": finding.get("endpoint", "/api/v1/unknown")
                            }
                        }
                    }
                ],
                "properties": {
                    "severity": finding.get("severity", "HIGH"),
                    "auditRef": finding.get("audit_ref"),
                    "proof": finding.get("proof")
                }
            })

        return {
            "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
            "version": "2.1.0",
            "runs": [
                {
                    "tool": {
                        "driver": {
                            "name": "Agentic Real-Time DAST",
                            "version": "1.0.0",
                            "informationUri": "https://voyagehack.tbo.security",
                            "rules": rules
                        }
                    },
                    "results": results
                }
            ]
        }

    @staticmethod
    def to_json(sarif_data: Dict[str, Any], indent: int = 2) -> str:
        return json.dumps(sarif_data, indent=indent)
