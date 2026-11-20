# Agentic Real-Time DAST
## TBO Security Hackathon 2026 · VoyageHack 4.0

An autonomous, event-driven security intelligence system that continuously inspects, models, and tests production-like B2B travel platforms in near real time.

### Core Architecture Components

```
├── /gateway          # Deterministic safety proxy, rate limiter, audit logger
├── /recon            # Playwright crawler, JS AST parser, Trie log normalizer
├── /inventory        # Zombie/shadow classifier & OpenAPI 3.1 exporter
├── /executors        # Fast-lane IDOR, invariant library, tool wrappers
├── /verifier         # Multi-stage semantic oracle & negative control engine
├── /dashboard        # Web UI (live metrics, blocked requests, findings)
├── /test-target      # Practice multi-agency travel app with planted flaws
└── /orchestrator     # Change detection, deploy webhook listener, two-speed dispatcher
```

### Key Capabilities
1. **Business-Logic First**: Two-tenant differential testing, fare tampering, race conditions, privilege escalation.
2. **Zero False Positives**: 4-stage semantic verification (Transport -> Schema -> Canary Proof -> Negative Control).
3. **Safety by Construction**: Unbypassable deterministic gateway enforcing strict host allowlists, token bucket rate limiting, circuit breaker, synthetic balance preservation, and internal SSRF callback canaries.
4. **Two-Speed Execution**: Fast-Lane (<20s) for differential security checks and Deep-Lane (1-3 min) for multi-step state machine flows.
5. **Spec-Free Autonomous Discovery**: Trie-based path parameter collapsing, 30-90 day log diffing, Zombie & Shadow API classification, and OpenAPI 3.1 export with `x-dast-*` security metadata.
