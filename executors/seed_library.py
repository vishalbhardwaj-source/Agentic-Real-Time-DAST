"""
Travel Invariant Seed Library.
Pre-compiled test templates and proof conditions for high-severity B2B travel flaws.
"""

from typing import Dict, Any, List

TRAVEL_INVARIANTS = {
    "INVARIANT_BOLA_IDOR": {
        "id": "INV-001",
        "name": "Cross-Agency PNR/Booking Access (BOLA/IDOR)",
        "vector": "Broken Object Level Authorization",
        "speed_lane": "FAST",
        "severity": "CRITICAL",
        "description": "Agency B accesses Agency A's booking containing victim canary data."
    },
    "INVARIANT_FARE_TAMPERING": {
        "id": "INV-002",
        "name": "Client-Side Fare Tampering",
        "vector": "Client-Side Trust / Business Logic Flaw",
        "speed_lane": "DEEP",
        "severity": "CRITICAL",
        "description": "Altering totalFare from $1,250 to $12 during hold/confirm."
    },
    "INVARIANT_QUANTITY_NEGATIVE": {
        "id": "INV-003",
        "name": "Negative Quantity Exploitation",
        "vector": "Input Validation / Accounting Bypass",
        "speed_lane": "FAST",
        "severity": "HIGH",
        "description": "Submitting negative pax count to improperly credit agency wallet balance."
    },
    "INVARIANT_DOUBLE_REFUND": {
        "id": "INV-004",
        "name": "Double Refund Concurrent Race Condition",
        "vector": "Race Condition / Ledger Inconsistency",
        "speed_lane": "DEEP",
        "severity": "HIGH",
        "description": "Dispatching two concurrent refund requests within a 15-20ms window to double refund."
    },
    "INVARIANT_STEP_SKIPPING": {
        "id": "INV-005",
        "name": "Step-Skipping Payment Bypass",
        "vector": "State Flow Violation",
        "speed_lane": "DEEP",
        "severity": "CRITICAL",
        "description": "Calling /ticket-issue immediately after /hold, skipping /payment/process."
    },
    "INVARIANT_BFLA_ESCALATION": {
        "id": "INV-006",
        "name": "Sub-Agent Privilege Escalation (BFLA)",
        "vector": "Broken Function Level Authorization",
        "speed_lane": "FAST",
        "severity": "HIGH",
        "description": "Sub-agent modifying agency-wide wallet balance or markup overriding without admin role."
    }
}
