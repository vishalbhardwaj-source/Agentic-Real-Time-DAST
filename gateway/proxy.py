"""
Deterministic Safety Gateway Reverse Proxy.
Enforces default-deny scope allowlists, canary discipline, token-bucket rate limits,
circuit breakers, synthetic balance checks, and immutable audit logs.
"""

import json
import time
import uuid
from urllib.parse import urlparse
from typing import Dict, Any, Optional, Tuple
import httpx
from gateway.config import default_safety_config, SafetyConfig
from gateway.rate_limiter import RateLimitManager
from gateway.distributed_state import DistributedRateLimitManager
from gateway.vault import vault
from gateway.teardown import teardown_registry
from storage.db import default_db

class SafetyGateway:
    def __init__(self, config: Optional[SafetyConfig] = None, forward_client: Optional[httpx.AsyncClient] = None):
        self.config = config or default_safety_config
        if getattr(self.config, "use_distributed_rate_limiting", False):
            self.rate_limiter = DistributedRateLimitManager(
                global_rps=self.config.global_rate_limit_rps,
                endpoint_rps=self.config.endpoint_rate_limit_rps,
                redis_url=getattr(self.config, "redis_url", None)
            )
        else:
            self.rate_limiter = RateLimitManager(
                global_rps=self.config.global_rate_limit_rps,
                endpoint_rps=self.config.endpoint_rate_limit_rps
            )
        self.client = forward_client
        self.audit_log: list[Dict[str, Any]] = []

    def _log_audit_event(self, event: Dict[str, Any]):
        event["timestamp"] = time.time()
        event["event_id"] = f"audit-{uuid.uuid4().hex[:8]}"
        self.audit_log.append(event)
        try:
            default_db.record_audit_event(event)
        except Exception:
            pass
        try:
            with open(self.config.audit_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        except Exception:
            pass

    def evaluate_scope(self, url: str) -> Tuple[bool, str]:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        
        # 1. Allowlist Host check (Default Deny)
        if hostname not in self.config.allowed_hosts and not hostname.endswith(".internal"):
            return False, f"SCOPE_VIOLATION: Destination host '{hostname}' is not in allowed hosts."
            
        # 2. Port check
        if port not in self.config.allowed_ports:
            return False, f"SCOPE_VIOLATION: Destination port '{port}' is not in allowed ports."

        return True, "IN_SCOPE"

    def evaluate_payload_canary(self, payload: Any) -> Tuple[bool, str]:
        """
        Inspects payload for SSRF/callback URLs.
        Blocks external public canary services (Interactsh, Burp Collaborator, etc.).
        """
        payload_str = json.dumps(payload) if isinstance(payload, (dict, list)) else str(payload or "")
        for forbidden in self.config.forbidden_canary_domains:
            if forbidden in payload_str:
                return False, f"CANARY_DISCIPLINE_VIOLATION: Public callback domain '{forbidden}' is prohibited. Use internal canary '{self.config.internal_canary_host}'."
        return True, "CANARY_OK"

    async def forward_request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_data: Optional[Any] = None,
        persona: Optional[str] = None
    ) -> Dict[str, Any]:
        req_start = time.time()
        headers = headers or {}
        
        # 1. Scope Allowlist Verification
        scope_ok, scope_msg = self.evaluate_scope(url)
        if not scope_ok:
            self._log_audit_event({
                "verdict": "DROPPED",
                "reason": scope_msg,
                "method": method,
                "url": url,
                "persona": persona
            })
            return {
                "blocked": True,
                "status_code": 403,
                "verdict": "DROPPED_SCOPE_VIOLATION",
                "detail": scope_msg
            }

        # 2. Canary Safety Inspection (SSRF public canary check)
        canary_ok, canary_msg = self.evaluate_payload_canary(json_data)
        if not canary_ok:
            self._log_audit_event({
                "verdict": "DROPPED",
                "reason": canary_msg,
                "method": method,
                "url": url,
                "persona": persona
            })
            return {
                "blocked": True,
                "status_code": 400,
                "verdict": "DROPPED_CANARY_VIOLATION",
                "detail": canary_msg
            }

        # 3. Rate Limiting & Circuit Breaker
        parsed = urlparse(url)
        endpoint_key = f"{method}:{parsed.path}"
        rate_ok, rate_msg = self.rate_limiter.check_and_consume(endpoint_key)
        if not rate_ok:
            self._log_audit_event({
                "verdict": "DROPPED",
                "reason": rate_msg,
                "method": method,
                "url": url,
                "endpoint_key": endpoint_key
            })
            return {
                "blocked": True,
                "status_code": 429,
                "verdict": "THROTTLED_RATE_LIMIT",
                "detail": rate_msg
            }

        # 4. Attach Ephemeral Vault Token if Persona Provided
        if persona:
            token = vault.get_token_for_persona(persona)
            if token:
                headers["Authorization"] = f"Bearer {token}"

        # 5. Synthetic Balance Verification (for booking mutation)
        if method.upper() in ["POST", "PUT"] and ("/hold" in parsed.path or "/confirm" in parsed.path):
            current_bal = vault.get_agency_balance("AGENCY_A")
            if current_bal < self.config.min_synthetic_balance:
                vault.adjust_agency_balance("AGENCY_A", self.config.auto_topup_amount)
                self._log_audit_event({
                    "action": "SYNTHETIC_TOPUP",
                    "agency_id": "AGENCY_A",
                    "amount": self.config.auto_topup_amount,
                    "new_balance": vault.get_agency_balance("AGENCY_A")
                })

        # 6. Dispatch Request via HTTP Client
        try:
            if self.client:
                resp = await self.client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=json_data,
                    timeout=10.0
                )
                latency_ms = (time.time() - req_start) * 1000.0
                self.rate_limiter.record_response(latency_ms, resp.status_code)
                
                try:
                    resp_json = resp.json()
                except Exception:
                    resp_json = resp.text

                audit_record = {
                    "verdict": "FORWARDED",
                    "method": method,
                    "url": url,
                    "status_code": resp.status_code,
                    "latency_ms": round(latency_ms, 2),
                    "persona": persona
                }
                self._log_audit_event(audit_record)

                return {
                    "blocked": False,
                    "status_code": resp.status_code,
                    "latency_ms": latency_ms,
                    "headers": dict(resp.headers),
                    "data": resp_json,
                    "verdict": "ALLOWED"
                }
            else:
                # Mock forwarding when standalone
                latency_ms = (time.time() - req_start) * 1000.0
                self._log_audit_event({
                    "verdict": "SIMULATED_FORWARD",
                    "method": method,
                    "url": url,
                    "status_code": 200,
                    "latency_ms": latency_ms,
                    "persona": persona
                })
                return {
                    "blocked": False,
                    "status_code": 200,
                    "latency_ms": latency_ms,
                    "data": {"status": "FORWARDED_SIMULATED"},
                    "verdict": "ALLOWED"
                }

        except Exception as ex:
            latency_ms = (time.time() - req_start) * 1000.0
            self.rate_limiter.record_response(latency_ms, 500)
            self._log_audit_event({
                "verdict": "ERROR",
                "method": method,
                "url": url,
                "error": str(ex),
                "latency_ms": latency_ms
            })
            return {
                "blocked": True,
                "status_code": 502,
                "verdict": "UPSTREAM_ERROR",
                "detail": str(ex)
            }
