"""
Deterministic Safety Gateway Configuration
Enforces default-deny scope allowlists, internal canary hosts, and rate limits.
"""

from pydantic import BaseModel, Field
from typing import List, Set, Optional

class SafetyConfig(BaseModel):
    # Hostnames permitted for testing (Default Deny)
    allowed_hosts: Set[str] = {
        "127.0.0.1",
        "localhost",
        "staging.travel-target.internal",
        "api-staging.voyage.tbo.internal"
    }
    
    # Allowed port numbers
    allowed_ports: Set[int] = {80, 443, 8000, 8080, 9000}
    
    # Blocked public canary / OAST domains (strictly forbidden in hackathon scope)
    forbidden_canary_domains: Set[str] = {
        "interact.sh",
        "oast.fun",
        "oast.live",
        "oast.site",
        "burpcollaborator.net",
        "oastify.com",
        "webhook.site",
        "requestbin.net",
        "pipedream.net",
        "ngrok.io",
        "ngrok-free.app"
    }
    
    # In-scope internal callback canary host
    internal_canary_host: str = "canary.staging-internal.tbo-security.internal"
    
    # Distributed Rate Limiting & Redis Configuration
    use_distributed_rate_limiting: bool = True
    redis_url: Optional[str] = None # e.g. "redis://127.0.0.1:6379/0"
    
    # Rate limiting thresholds
    global_rate_limit_rps: float = 25.0
    endpoint_rate_limit_rps: float = 5.0
    
    # Circuit breaker thresholds
    max_latency_ms: float = 800.0
    max_error_5xx_rate: float = 0.03 # 3%
    circuit_breaker_window_seconds: float = 10.0
    
    # Synthetic balance minimum ($5,000)
    min_synthetic_balance: float = 5000.0
    auto_topup_amount: float = 10000.0
    
    # Synthetic object identifier prefix
    synthetic_prefix: str = "TEST_DAST_AUTO_"
    
    # Audit log location
    audit_log_path: str = "gateway_audit.jsonl"

default_safety_config = SafetyConfig()
