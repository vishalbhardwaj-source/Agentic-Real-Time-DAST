"""
Zombie & Shadow API Inventory Classifier.
Cross-references discovered attack surface (crawl/AST) against 30-90 day normalized gateway logs.
"""

from typing import Dict, List, Set, Any, Optional
from datetime import datetime, timezone

class RouteClassification:
    ACTIVE = "active"
    ZOMBIE = "zombie"
    SHADOW = "shadow"
    UNMAPPED_NOISE = "unmapped_noise"

class InventoryClassifier:
    def __init__(self):
        # Maps canonical route -> metadata dict
        self.inventory: Dict[str, Dict[str, Any]] = {}

    def classify_endpoints(
        self,
        discovered_map_routes: List[str],
        gateway_log_routes: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """
        discovered_map_routes: Routes identified by crawler / AST / Knowledge Graph.
        gateway_log_routes: Dict mapping collapsed route -> { 'last_seen': timestamp, 'call_count': int }
        """
        self.inventory.clear()
        discovered_set = set(discovered_map_routes)
        log_set = set(gateway_log_routes.keys())

        # 1. Active & Zombie
        for route in discovered_set:
            if route in log_set:
                log_data = gateway_log_routes[route]
                self.inventory[route] = {
                    "route": route,
                    "classification": RouteClassification.ACTIVE,
                    "last_seen_traffic": log_data.get("last_seen"),
                    "call_count": log_data.get("call_count", 0),
                    "tested_roles": ["agency_admin", "agency_agent", "sub_agent", "unauthenticated"],
                    "security_posture": "UNTESTED",
                    "findings": []
                }
            else:
                # Discovered in map/code, but absent in traffic logs = ZOMBIE API
                self.inventory[route] = {
                    "route": route,
                    "classification": RouteClassification.ZOMBIE,
                    "last_seen_traffic": None,
                    "call_count": 0,
                    "tested_roles": ["unauthenticated"],
                    "security_posture": "UNTESTED",
                    "findings": []
                }

        # 2. Shadow APIs (Present in live traffic logs, but not in map/code)
        for route in log_set:
            if route not in discovered_set:
                log_data = gateway_log_routes[route]
                self.inventory[route] = {
                    "route": route,
                    "classification": RouteClassification.SHADOW,
                    "last_seen_traffic": log_data.get("last_seen"),
                    "call_count": log_data.get("call_count", 0),
                    "tested_roles": [],
                    "security_posture": "UNTESTED",
                    "findings": []
                }

        return self.inventory

    def get_summary(self) -> Dict[str, int]:
        summary = {
            RouteClassification.ACTIVE: 0,
            RouteClassification.ZOMBIE: 0,
            RouteClassification.SHADOW: 0,
            "total": len(self.inventory)
        }
        for item in self.inventory.values():
            c = item["classification"]
            if c in summary:
                summary[c] += 1
        return summary
