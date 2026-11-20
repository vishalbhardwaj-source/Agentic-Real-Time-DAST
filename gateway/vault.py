"""
Test Account Vault & Ephemeral Session Tokens.
Prevents agents from handling raw production or permanent credentials.
"""

from typing import Dict, Optional, Any
import uuid

class AccountVault:
    def __init__(self):
        # Maps agency role to internal configuration and session tokens
        self._vault: Dict[str, Dict[str, Any]] = {
            "Agency_A_Admin": {
                "agency_id": "AGENCY_A",
                "role": "agency_admin",
                "active_token": "token_agency_a_admin",
                "balance": 15000.00
            },
            "Agency_A_Agent": {
                "agency_id": "AGENCY_A",
                "role": "agency_agent",
                "active_token": "token_agency_a_agent",
                "balance": 15000.00
            },
            "Agency_A_SubAgent": {
                "agency_id": "AGENCY_A",
                "role": "sub_agent",
                "active_token": "token_agency_a_subagent",
                "balance": 15000.00
            },
            "Agency_B_Admin": {
                "agency_id": "AGENCY_B",
                "role": "agency_admin",
                "active_token": "token_agency_b_admin",
                "balance": 8500.00
            },
            "Unauthenticated": {
                "agency_id": None,
                "role": "unauthenticated",
                "active_token": None,
                "balance": 0.00
            }
        }

    def get_token_for_persona(self, persona: str) -> Optional[str]:
        account = self._vault.get(persona)
        if account:
            return account["active_token"]
        return None

    def get_agency_balance(self, agency_id: str) -> float:
        for acc in self._vault.values():
            if acc.get("agency_id") == agency_id:
                return acc.get("balance", 0.0)
        return 0.0

    def adjust_agency_balance(self, agency_id: str, delta: float):
        for acc in self._vault.values():
            if acc.get("agency_id") == agency_id:
                acc["balance"] = max(0.0, acc.get("balance", 0.0) + delta)

vault = AccountVault()
