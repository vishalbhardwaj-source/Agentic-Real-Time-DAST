import pytest
import yaml
from inventory.classifier import InventoryClassifier, RouteClassification
from inventory.openapi_exporter import OpenAPIExporter

def test_inventory_classification():
    classifier = InventoryClassifier()

    discovered_routes = [
        "/api/v1/bookings/{bookingId}",
        "/api/v1/flights/hold",
        "/api/old/bookings/{bookingId}" # Zombie
    ]

    log_routes = {
        "/api/v1/bookings/{bookingId}": {"last_seen": "2026-11-20T10:00:00Z", "call_count": 1420},
        "/api/v1/flights/hold": {"last_seen": "2026-11-20T10:15:00Z", "call_count": 890},
        "/api/v1/legacy/shadow-checkout": {"last_seen": "2026-11-20T09:40:00Z", "call_count": 15} # Shadow
    }

    inv = classifier.classify_endpoints(discovered_routes, log_routes)
    
    assert inv["/api/v1/bookings/{bookingId}"]["classification"] == RouteClassification.ACTIVE
    assert inv["/api/old/bookings/{bookingId}"]["classification"] == RouteClassification.ZOMBIE
    assert inv["/api/v1/legacy/shadow-checkout"]["classification"] == RouteClassification.SHADOW

    summary = classifier.get_summary()
    assert summary["active"] == 2
    assert summary["zombie"] == 1
    assert summary["shadow"] == 1

def test_openapi_31_export():
    classifier = InventoryClassifier()
    discovered_routes = ["/api/v1/bookings/{bookingId}"]
    log_routes = {"/api/v1/bookings/{bookingId}": {"last_seen": "2026-11-20T10:00:00Z", "call_count": 500}}
    inv = classifier.classify_endpoints(discovered_routes, log_routes)

    exporter = OpenAPIExporter()
    findings = {
        "/api/v1/bookings/{bookingId}": [
            {
                "id": "FINDING-IDOR-004",
                "type": "Cross-Agency BOLA/IDOR",
                "severity": "CRITICAL",
                "audit_ref": "audit-38f921"
            }
        ]
    }
    spec = exporter.generate_spec(inv, findings)
    
    assert spec["openapi"] == "3.1.0"
    path_item = spec["paths"]["/api/v1/bookings/{bookingId}"]["get"]
    assert path_item["x-dast-inventory-classification"] == "active"
    assert path_item["x-dast-security-posture"] == "VULNERABLE"
    assert len(path_item["x-dast-findings-summary"]) == 1
    assert path_item["x-dast-findings-summary"][0]["id"] == "FINDING-IDOR-004"

    yaml_str = exporter.export_yaml(spec)
    parsed_yaml = yaml.safe_load(yaml_str)
    assert parsed_yaml["openapi"] == "3.1.0"
