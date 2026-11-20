"""
Deterministic Token Bucket Rate Limiter & Circuit Breaker.
Monitors endpoint and global request rates, response latencies, and 5xx error spikes.
"""

import time
from collections import deque
from typing import Dict, Tuple

class TokenBucket:
    def __init__(self, rate: float, capacity: float):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.time()

    def consume(self, tokens: float = 1.0) -> bool:
        now = time.time()
        elapsed = now - self.last_update
        self.last_update = now
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

class CircuitBreaker:
    def __init__(self, latency_threshold_ms: float = 800.0, error_rate_threshold: float = 0.03, window_seconds: float = 10.0):
        self.latency_threshold_ms = latency_threshold_ms
        self.error_rate_threshold = error_rate_threshold
        self.window_seconds = window_seconds
        # Queue of tuples: (timestamp, latency_ms, is_5xx)
        self.history = deque()
        self.is_open = False
        self.throttled_until = 0.0

    def record_result(self, latency_ms: float, status_code: int):
        now = time.time()
        is_5xx = 500 <= status_code < 600
        self.history.append((now, latency_ms, is_5xx))
        self._prune(now)
        self._evaluate(now)

    def _prune(self, now: float):
        cutoff = now - self.window_seconds
        while self.history and self.history[0][0] < cutoff:
            self.history.popleft()

    def _evaluate(self, now: float):
        if not self.history:
            self.is_open = False
            return

        total = len(self.history)
        avg_latency = sum(item[1] for item in self.history) / total
        num_5xx = sum(1 for item in self.history if item[2])
        error_rate = num_5xx / total

        if avg_latency > self.latency_threshold_ms or (total >= 10 and error_rate > self.error_rate_threshold):
            self.is_open = True
            # Throttle for 5 seconds
            self.throttled_until = now + 5.0
        elif now > self.throttled_until:
            self.is_open = False

    def can_proceed(self) -> Tuple[bool, str]:
        now = time.time()
        if self.is_open and now < self.throttled_until:
            return False, f"CIRCUIT_BREAKER_ACTIVE: throttled until {self.throttled_until - now:.1f}s remaining"
        self.is_open = False
        return True, "HEALTH_OK"

class RateLimitManager:
    def __init__(self, global_rps: float = 25.0, endpoint_rps: float = 5.0):
        self.global_bucket = TokenBucket(rate=global_rps, capacity=global_rps)
        self.endpoint_rps = endpoint_rps
        self.endpoint_buckets: Dict[str, TokenBucket] = {}
        self.circuit_breaker = CircuitBreaker()

    def check_and_consume(self, endpoint_key: str) -> Tuple[bool, str]:
        cb_ok, cb_msg = self.circuit_breaker.can_proceed()
        if not cb_ok:
            return False, cb_msg

        if not self.global_bucket.consume(1.0):
            return False, "GLOBAL_RATE_LIMIT_EXCEEDED (Max 25 RPS)"

        if endpoint_key not in self.endpoint_buckets:
            self.endpoint_buckets[endpoint_key] = TokenBucket(rate=self.endpoint_rps, capacity=self.endpoint_rps)

        if not self.endpoint_buckets[endpoint_key].consume(1.0):
            return False, f"ENDPOINT_RATE_LIMIT_EXCEEDED for {endpoint_key} (Max 5 RPS)"

        return True, "ALLOWED"

    def record_response(self, latency_ms: float, status_code: int):
        self.circuit_breaker.record_result(latency_ms, status_code)
