"""
Unit and integration tests for Distributed State & Rate Limiter Layer.
"""

import time
import pytest
from gateway.distributed_state import LocalAtomicBackend, DistributedRateLimitManager, RedisDistributedBackend

def test_local_atomic_rate_limiter_tokens():
    backend = LocalAtomicBackend()
    
    # 5 tokens capacity, 5 tokens/sec
    assert backend.check_and_consume_token("test_key", rate=5.0, capacity=5.0, tokens=3.0) is True
    assert backend.check_and_consume_token("test_key", rate=5.0, capacity=5.0, tokens=2.0) is True
    # Bucket now empty
    assert backend.check_and_consume_token("test_key", rate=5.0, capacity=5.0, tokens=1.0) is False

def test_local_atomic_circuit_breaker():
    backend = LocalAtomicBackend()
    
    # Normal metrics
    for _ in range(5):
        backend.record_circuit_metric(latency_ms=100.0, is_5xx=False)
    
    is_open, msg = backend.is_circuit_open(latency_threshold_ms=800.0)
    assert is_open is False
    assert msg == "HEALTH_OK"

    # Spike in 5xx errors
    for _ in range(15):
        backend.record_circuit_metric(latency_ms=950.0, is_5xx=True)

    is_open, msg = backend.is_circuit_open(latency_threshold_ms=800.0)
    assert is_open is True
    assert "CIRCUIT_BREAKER" in msg

def test_distributed_rate_limit_manager():
    mgr = DistributedRateLimitManager(global_rps=10.0, endpoint_rps=2.0)
    
    # First 2 should succeed for specific endpoint
    ok1, _ = mgr.check_and_consume("GET:/api/v1/test")
    ok2, _ = mgr.check_and_consume("GET:/api/v1/test")
    assert ok1 is True
    assert ok2 is True

    # Third should exceed endpoint limit (2 RPS)
    ok3, msg3 = mgr.check_and_consume("GET:/api/v1/test")
    assert ok3 is False
    assert "ENDPOINT_RATE_LIMIT_EXCEEDED" in msg3
