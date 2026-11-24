"""
Distributed Gateway State & Synchronization Layer.
Provides cluster-wide rate limiting, distributed circuit breaker, and cross-instance state synchronization.
Supports both Redis (cluster / sentinel) and an in-process thread-safe atomic fallback.
"""

import time
import json
import threading
from typing import Dict, Any, Optional, Tuple

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    redis = None
    REDIS_AVAILABLE = False

class DistributedStateBackend:
    def check_and_consume_token(self, key: str, rate: float, capacity: float, tokens: float = 1.0) -> bool:
        raise NotImplementedError

    def record_circuit_metric(self, latency_ms: float, is_5xx: bool, window_seconds: float = 10.0):
        raise NotImplementedError

    def is_circuit_open(self, latency_threshold_ms: float = 800.0, error_threshold: float = 0.03) -> Tuple[bool, str]:
        raise NotImplementedError

    def get_shared_value(self, key: str, default: Any = None) -> Any:
        raise NotImplementedError

    def set_shared_value(self, key: str, value: Any):
        raise NotImplementedError


class LocalAtomicBackend(DistributedStateBackend):
    """
    Thread-safe in-process fallback with atomic locking for single-node / local clusters.
    """
    def __init__(self):
        self._lock = threading.RLock()
        self._buckets: Dict[str, Dict[str, float]] = {}
        self._circuit_events = []
        self._shared_kv: Dict[str, Any] = {}
        self._throttled_until = 0.0

    def check_and_consume_token(self, key: str, rate: float, capacity: float, tokens: float = 1.0) -> bool:
        now = time.time()
        with self._lock:
            bucket = self._buckets.get(key)
            if not bucket:
                bucket = {"tokens": capacity, "last_update": now}
                self._buckets[key] = bucket

            elapsed = now - bucket["last_update"]
            bucket["last_update"] = now
            bucket["tokens"] = min(capacity, bucket["tokens"] + elapsed * rate)

            if bucket["tokens"] >= tokens:
                bucket["tokens"] -= tokens
                return True
            return False

    def record_circuit_metric(self, latency_ms: float, is_5xx: bool, window_seconds: float = 10.0):
        now = time.time()
        with self._lock:
            self._circuit_events.append((now, latency_ms, is_5xx))
            # prune
            cutoff = now - window_seconds
            self._circuit_events = [e for e in self._circuit_events if e[0] >= cutoff]

    def is_circuit_open(self, latency_threshold_ms: float = 800.0, error_threshold: float = 0.03) -> Tuple[bool, str]:
        now = time.time()
        with self._lock:
            if now < self._throttled_until:
                return True, f"CIRCUIT_BREAKER_ACTIVE: throttled until {self._throttled_until - now:.1f}s remaining"

            if not self._circuit_events:
                return False, "HEALTH_OK"

            total = len(self._circuit_events)
            avg_lat = sum(e[1] for e in self._circuit_events) / total
            num_5xx = sum(1 for e in self._circuit_events if e[2])
            err_rate = num_5xx / total

            if avg_lat > latency_threshold_ms or (total >= 10 and err_rate > error_threshold):
                self._throttled_until = now + 5.0
                return True, "CIRCUIT_BREAKER_TRIGGERED: Elevated latency or 5xx rate in cluster"

            return False, "HEALTH_OK"

    def get_shared_value(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._shared_kv.get(key, default)

    def set_shared_value(self, key: str, value: Any):
        with self._lock:
            self._shared_kv[key] = value


TOKEN_BUCKET_LUA = """
local key = KEYS[1]
local rate = tonumber(ARGV[1])
local capacity = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local requested = tonumber(ARGV[4])

local data = redis.call('HMGET', key, 'tokens', 'ts')
local current_tokens = tonumber(data[1])
local last_ts = tonumber(data[2])

if not current_tokens then
    current_tokens = capacity
    last_ts = now
end

local elapsed = math.max(0, now - last_ts)
current_tokens = math.min(capacity, current_tokens + elapsed * rate)

if current_tokens >= requested then
    current_tokens = current_tokens - requested
    redis.call('HMSET', key, 'tokens', current_tokens, 'ts', now)
    redis.call('EXPIRE', key, 60)
    return 1
else
    redis.call('HMSET', key, 'tokens', current_tokens, 'ts', now)
    redis.call('EXPIRE', key, 60)
    return 0
end
"""

class RedisDistributedBackend(DistributedStateBackend):
    """
    Production Redis Backend: Uses atomic Lua script for multi-gateway cluster synchronization
    with zero check-then-act race conditions.
    """
    def __init__(self, redis_url: str = "redis://127.0.0.1:6379/0"):
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        self._local_fallback = LocalAtomicBackend()
        self._script_sha = None
        try:
            self._script_sha = self.redis_client.script_load(TOKEN_BUCKET_LUA)
        except Exception:
            pass

    def check_and_consume_token(self, key: str, rate: float, capacity: float, tokens: float = 1.0) -> bool:
        try:
            now = time.time()
            bucket_key = f"voyage:ratelimit:{key}"
            
            # Execute atomic token-bucket Lua script
            if self._script_sha:
                res = self.redis_client.evalsha(self._script_sha, 1, bucket_key, rate, capacity, now, tokens)
            else:
                res = self.redis_client.eval(TOKEN_BUCKET_LUA, 1, bucket_key, rate, capacity, now, tokens)
                
            return bool(res == 1)
        except Exception:
            # Automatic graceful fallback to local backend on Redis connection issue
            return self._local_fallback.check_and_consume_token(key, rate, capacity, tokens)

    def record_circuit_metric(self, latency_ms: float, is_5xx: bool, window_seconds: float = 10.0):
        try:
            event = json.dumps({"ts": time.time(), "lat": latency_ms, "5xx": is_5xx})
            self.redis_client.lpush("voyage:circuit:metrics", event)
            self.redis_client.ltrim("voyage:circuit:metrics", 0, 200)
            self.redis_client.expire("voyage:circuit:metrics", int(window_seconds * 2))
        except Exception:
            self._local_fallback.record_circuit_metric(latency_ms, is_5xx, window_seconds)

    def is_circuit_open(self, latency_threshold_ms: float = 800.0, error_threshold: float = 0.03) -> Tuple[bool, str]:
        try:
            throttled = self.redis_client.get("voyage:circuit:throttled_until")
            now = time.time()
            if throttled and float(throttled) > now:
                return True, f"CIRCUIT_BREAKER_ACTIVE: throttled until {float(throttled) - now:.1f}s remaining"

            events_raw = self.redis_client.lrange("voyage:circuit:metrics", 0, 100)
            if not events_raw:
                return False, "HEALTH_OK"

            parsed = [json.loads(e) for e in events_raw]
            total = len(parsed)
            avg_lat = sum(e["lat"] for e in parsed) / total
            num_5xx = sum(1 for e in parsed if e["5xx"])
            err_rate = num_5xx / total

            if avg_lat > latency_threshold_ms or (total >= 10 and err_rate > error_threshold):
                self.redis_client.set("voyage:circuit:throttled_until", now + 5.0, ex=10)
                return True, "CIRCUIT_BREAKER_TRIGGERED: Cluster-wide latency / 5xx anomaly"

            return False, "HEALTH_OK"
        except Exception:
            return self._local_fallback.is_circuit_open(latency_threshold_ms, error_threshold)

    def get_shared_value(self, key: str, default: Any = None) -> Any:
        try:
            val = self.redis_client.get(f"voyage:shared:{key}")
            if val is not None:
                return json.loads(val)
            return default
        except Exception:
            return self._local_fallback.get_shared_value(key, default)

    def set_shared_value(self, key: str, value: Any):
        try:
            self.redis_client.set(f"voyage:shared:{key}", json.dumps(value), ex=86400)
        except Exception:
            self._local_fallback.set_shared_value(key, value)


class DistributedRateLimitManager:
    """
    Gateway rate limiter and health monitor powered by distributed state backend.
    """
    def __init__(
        self,
        global_rps: float = 25.0,
        endpoint_rps: float = 5.0,
        redis_url: Optional[str] = None
    ):
        self.global_rps = global_rps
        self.endpoint_rps = endpoint_rps
        
        if redis_url and REDIS_AVAILABLE:
            self.backend: DistributedStateBackend = RedisDistributedBackend(redis_url)
        else:
            self.backend = LocalAtomicBackend()

    def check_and_consume(self, endpoint_key: str) -> Tuple[bool, str]:
        # 1. Circuit breaker health check
        cb_open, cb_msg = self.backend.is_circuit_open()
        if cb_open:
            return False, cb_msg

        # 2. Global Rate Limit
        if not self.backend.check_and_consume_token("global", self.global_rps, self.global_rps, 1.0):
            return False, f"GLOBAL_RATE_LIMIT_EXCEEDED (Max {self.global_rps} RPS across cluster)"

        # 3. Endpoint Rate Limit
        if not self.backend.check_and_consume_token(f"ep:{endpoint_key}", self.endpoint_rps, self.endpoint_rps, 1.0):
            return False, f"ENDPOINT_RATE_LIMIT_EXCEEDED for {endpoint_key} (Max {self.endpoint_rps} RPS)"

        return True, "ALLOWED"

    def record_response(self, latency_ms: float, status_code: int):
        is_5xx = 500 <= status_code < 600
        self.backend.record_circuit_metric(latency_ms, is_5xx)
