# Agentic Real-Time DAST
## TBO Security Hackathon 2026 · VoyageHack 4.0

An autonomous, event-driven security intelligence system that continuously inspects, models, and tests production-like B2B travel platforms in near real time.

---

### Core Architecture Components

```
├── /gateway          # Deterministic safety proxy, distributed rate limiter, audit logger
│   ├── proxy.py              # Default-deny reverse proxy & SSRF canary barrier
│   ├── distributed_state.py  # Cluster-wide Redis & local atomic rate limiter / circuit breaker
│   └── vault.py              # Synthetic balance & multi-tenant persona tokens
├── /recon            # Autonomous discovery & reconnaissance
│   ├── playwright_crawler.py # Headless Playwright multi-role browser crawler
│   ├── trie_collapser.py     # High-cardinality dynamic path parameter normalizer
│   ├── knowledge_graph.py    # NetworkX property graph of travel domain state flows
│   └── ast_extractor.py      # Frontend bundle & route literal extractor
├── /inventory        # Zombie & Shadow API classification
│   ├── classifier.py         # 30-90 day gateway traffic log reconciler
│   └── openapi_exporter.py   # OpenAPI 3.1 exporter with x-dast-* security extensions
├── /executors        # Two-speed vulnerability execution engines
│   ├── fast_lane.py          # Differential two-tenant IDOR (<20s SLA)
│   ├── deep_lane.py          # Stateful multi-step business logic reasoning
│   ├── llm_agent.py          # Dynamic LLM state machine reasoning & attack synthesizer
│   └── seed_library.py       # Travel domain business invariant catalogue
├── /verifier         # Multi-stage semantic oracle & zero false positive engine
│   ├── semantic_oracle.py    # 4-stage validation (Transport -> Schema -> Canary -> Neg Control)
│   ├── severity_engine.py    # Travel financial impact scoring & root-cause deduplication
│   ├── sarif_exporter.py     # OASIS SARIF v2.1.0 standard exporter
│   └── retest_agent.py       # Automated patch verification & auto-close loop
├── /storage          # Enterprise persistence & historical telemetry
│   └── db.py                 # SQLite WAL & PostgreSQL store for runs, findings, audits, and metrics
├── /dashboard        # Web UI (live metrics, blocked requests, findings)
│   ├── server.py             # FastAPI SOC dashboard server & REST metrics APIs
│   └── templates/index.html  # Impeccable real-time security operations center
├── /test_target      # Practice multi-agency travel app with planted flaws
│   └── app.py                # Multi-tenant API (BOLA/IDOR, fare tampering, step skipping, race window)
└── /orchestrator     # Change detection, deploy webhook listener, two-speed dispatcher
    └── pipeline.py           # End-to-end autonomous DAST coordination pipeline
```

---

### Key Capabilities

1. **Business-Logic First**: Two-tenant differential testing, client-side fare tampering, double-refund race conditions, negative quantity cart exploits, and silent privilege escalation.
2. **Zero False Positives**: 4-stage semantic verification (Transport Layer $\rightarrow$ Inverted Schema Oracle $\rightarrow$ Confidential Canary Proof $\rightarrow$ Synthetic 404 Negative Control).
3. **Safety by Construction**: Unbypassable deterministic gateway enforcing strict host allowlists, token bucket rate limiting, circuit breaker, synthetic balance preservation, and internal SSRF callback canaries.
4. **Two-Speed Execution Architecture**: Fast-Lane (<20s SLA, typically ~0.05s) for differential security checks and Deep-Lane (1–3 min) for stateful multi-step business flows.
5. **Spec-Free Autonomous Discovery**: Trie-based dynamic path parameter collapsing, 30–90 day log diffing, Zombie & Shadow API classification, and OpenAPI 3.1 export with `x-dast-*` security metadata.

---

### Production Enhancements

- **Autonomous LLM State Machine Reasoner (`executors/llm_agent.py`)**: Analyzes the App Knowledge Graph to synthesize multi-step attack hypotheses (state-skipping, micro-fare tampering, negative cart quantity). Supports Gemini API (`GEMINI_API_KEY`), OpenAI API (`OPENAI_API_KEY`), and offline autonomous CoT synthesis.
- **Distributed Gateway State (`gateway/distributed_state.py`)**: Synchronizes token bucket rate limits and circuit breaker health anomalies across distributed gateway replicas using Redis with an atomic local thread-safe fallback.
- **Active Playwright Multi-Role Crawler (`recon/playwright_crawler.py`)**: Automates headless Chromium sessions across agency personas to map authenticated client-side single-page applications (SPAs), dynamic XHR/fetch traffic, and role access matrices.
- **Persistent Storage & Analytics (`storage/db.py`)**: High-concurrency SQLite WAL engine recording execution runs, verified findings with oracle proofs, real-time audit trails, and inventory snapshots with historical time-series analytics.

---

### Verification & Testing

The test suite includes **38 comprehensive tests** covering all modules:

```bash
# Run the complete test suite
python -m pytest -v

# Run the end-to-end interactive demonstration
python run_demo.py

# Launch the Impeccable Security Mission Control Dashboard
python -m uvicorn dashboard.server:dashboard_app --reload --port 8000
```
