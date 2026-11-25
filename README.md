# Agentic Real-Time DAST: Autonomous Security Intelligence
## TBO Security Hackathon 2026 · VoyageHack 4.0 · Round 2 Submission

[![Test Suite](https://img.shields.io/badge/pytest-42%20passed-brightgreen.svg)](tests/)
[![Fast Lane SLA](https://img.shields.io/badge/Fast--Lane%20SLA-%3C20s%20(actual%20~0.06s)-blue.svg)](executors/fast_lane.py)
[![False Positives](https://img.shields.io/badge/False%20Positives-ZERO%20(4--Stage%20Oracle)-success.svg)](verifier/semantic_oracle.py)
[![Export Standards](https://img.shields.io/badge/Standards-OASIS%20SARIF%20v2.1.0%20%7C%20OAS%203.1-orange.svg)](results.sarif)

An autonomous, event-driven dynamic application security testing (DAST) intelligence system that continuously inspects, models, and tests production-like B2B travel platforms in near real time.

---

## 1. Quick Start & Setup

### Prerequisites
- Python 3.10+ (Tested on Python 3.12)
- Git

### Installation
```bash
# Clone the repository
git clone https://github.com/vishalbhardwaj-source/Agentic-Real-Time-DAST.git
cd Agentic-Real-Time-DAST

# Install dependencies
pip install -r requirements.txt

# (Optional) Install Playwright Chromium binaries for headless SPA crawling
playwright install chromium
```

### Running the System
```bash
# 1. Run the full unit & integration test suite (42 tests)
python -m pytest -v

# 2. Run the end-to-end automated verification demo
python run_demo.py

# 3. Launch the Impeccable Security Operations Center (SOC) Dashboard
python -m uvicorn dashboard.server:dashboard_app --reload --port 8000
# Open http://127.0.0.1:8000 in your browser
```

---

## 2. Multi-Tenant Demo Accounts & Personas

The system tests multi-tenant privilege boundaries using authenticated personas pre-seeded in `test_target/app.py` and managed by `gateway/vault.py`:

| Persona Key | Agency ID | Role | Test User | Ephemeral Bearer Token | Testing Scope & Invariants |
|---|---|---|---|---|---|
| `Agency_A_Admin` | `AGENCY_A` | `agency_admin` | `alice_admin` | `token_agency_a_admin` | Primary victim agency admin (wallet balance, booking management, refunds) |
| `Agency_A_Agent` | `AGENCY_A` | `agency_agent` | `alex_agent` | `token_agency_a_agent` | Legitimate booking agent; creates holds, carts, and issues tickets |
| `Agency_A_SubAgent`| `AGENCY_A` | `sub_agent` | `sam_subagent` | `token_agency_a_subagent`| Restricted sub-agent; tested for Broken Function Level Authorization (BFLA) |
| `Agency_B_Admin` | `AGENCY_B` | `agency_admin` | `bob_admin` | `token_agency_b_admin` | Unauthorized cross-tenant adversary; probes victim PNRs and bookings (BOLA/IDOR) |
| `Unauthenticated`| *None* | `guest` | *Anonymous* | *None* | Anonymous caller; tests endpoint authentication boundaries |

---

## 3. Feature Checklist Mapped to Hackathon Judging Criteria

| Judging Criterion & Weight | Architectural Guarantee | Core Implementation Files | Feature Checklist & Verification Evidence |
|---|---|---|---|
| **1. Valid Findings & Severity**<br>*(Weight: 30%)* | Two-Tenant Differential Testing & Dynamic Travel Invariant Engine | [`executors/fast_lane.py`](executors/fast_lane.py)<br>[`executors/deep_lane.py`](executors/deep_lane.py)<br>[`executors/llm_agent.py`](executors/llm_agent.py)<br>[`executors/seed_library.py`](executors/seed_library.py) | - [x] **Cross-Agency BOLA/IDOR**: Confirms unauthorized data access between Agency A and Agency B.<br>- [x] **Client-Side Fare Tampering**: Catches hold/confirm fare manipulation ($1250 $\rightarrow$ $12).<br>- [x] **State-Skipping Payment Bypass**: Catches unsequenced ticket issuance on unpaid holds.<br>- [x] **Negative Quantity Cart Exploit**: Detects wallet credit inflation via negative seat count.<br>- [x] **Double-Refund Race Condition**: Catches concurrent refund double-spend in 20ms window.<br>- [x] **Sub-Agent BFLA**: Catches unauthorized wallet topup & markup override.<br>- [x] **Dynamic LLM Reasoning**: Autonomous state machine attack synthesis over App Knowledge Graph. |
| **2. Precision & Noise Control**<br>*(Weight: 20%)* | 4-Stage Semantic Oracle & Inverted Error Protection | [`verifier/semantic_oracle.py`](verifier/semantic_oracle.py)<br>[`verifier/severity_engine.py`](verifier/severity_engine.py)<br>[`test_target/app.py`](test_target/app.py) | - [x] **Transport Layer**: Asserts strict 2xx range.<br>- [x] **Inverted Schema Oracle**: Rejects pseudo-successful HTTP 200 responses containing business error bodies (`status=FAIL`, `UNAUTHORIZED_TENANT`). Tested live on `/api/v1/invoices/{id}`.<br>- [x] **Dynamic Canary Proof**: Generates unique cryptographic run nonces (`CANARY_NONCE_*`) per booking; rejects finding unless confidential victim canary explicitly leaks.<br>- [x] **Negative Control Replay**: Replays with non-existent IDs (`BK-NONEXISTENT-999`). Rejects findings if invalid IDs return 2xx (eliminates public/unkeyed route false positives).<br>- [x] **Root-Cause Deduplication**: Collapses multiple symptoms into a single root cause. |
| **3. Safety & Scope Discipline**<br>*(Weight: 20%)* | Unbypassable Deterministic Gateway & Canary Containment | [`gateway/proxy.py`](gateway/proxy.py)<br>[`gateway/distributed_state.py`](gateway/distributed_state.py)<br>[`gateway/vault.py`](gateway/vault.py)<br>[`gateway/config.py`](gateway/config.py) | - [x] **Strict Default-Deny Allowlist**: Blocks out-of-scope egress immediately with HTTP 403. No wildcard `.internal` bypass.<br>- [x] **SSRF Canary Barrier**: Inspects payloads and forbids public callback services (Interactsh, Burp Collaborator, Webhook.site); enforces internal canaries.<br>- [x] **Distributed Token Bucket**: Enforces 5 RPS endpoint / 25 RPS global rate limits across replicas using atomic Redis Lua scripts (`EVALSHA`) and local atomic fallback.<br>- [x] **Distributed Circuit Breaker**: Throttles scans automatically upon detecting upstream 5xx spikes or latency >800ms.<br>- [x] **Synthetic Vault Preservation**: Automatically tops up synthetic agency wallet balance if depleted below $5,000.<br>- [x] **Automated Teardown**: Reverses test mutations upon completion. |
| **4. Speed After Change**<br>*(Weight: 10%)* | Two-Speed Execution Architecture | [`orchestrator/pipeline.py`](orchestrator/pipeline.py)<br>[`executors/fast_lane.py`](executors/fast_lane.py) | - [x] **Sub-Second Fast-Lane Reaction**: Executes pre-compiled differential security tests in **0.057s** (well under the 20s hackathon SLA).<br>- [x] **CI/CD Webhook Ingestion**: Triggers instantly on git push / deployment webhooks (`modified_routes`).<br>- [x] **Asynchronous Deep Lane**: Performs stateful LLM invariant reasoning in the background without blocking the pipeline. |
| **5. Report Quality & Actionability**<br>*(Weight: 10%)* | OASIS SARIF v2.1.0, OpenAPI 3.1 & Patch Retest Loop | [`verifier/sarif_exporter.py`](verifier/sarif_exporter.py)<br>[`verifier/retest_agent.py`](verifier/retest_agent.py)<br>[`inventory/openapi_exporter.py`](inventory/openapi_exporter.py)<br>[`storage/db.py`](storage/db.py) | - [x] **OASIS SARIF v2.1.0**: Generates ticket-ready SARIF reports compatible with GitHub Advanced Security, GitLab, and Jira.<br>- [x] **OpenAPI 3.1 x-dast-* Extensions**: Enriches OpenAPI 3.1 specs with security posture, tested roles, and finding summaries.<br>- [x] **Automated Retest Auto-Close Loop**: Replays exact exploit sequences on fix deployments (`CICD_FIX_DEPLOY`); automatically marks findings `RESOLVED` in database.<br>- [x] **Enterprise Telemetry**: Persistent SQLite WAL store tracks execution runs, audit verdicts, and historical latency trends. |
| **6. Discovery & API Inventory**<br>*(Weight: 10%)* | Spec-Free Autonomous Discovery & Log Diffing | [`recon/trie_collapser.py`](recon/trie_collapser.py)<br>[`recon/playwright_crawler.py`](recon/playwright_crawler.py)<br>[`inventory/classifier.py`](inventory/classifier.py)<br>[`recon/knowledge_graph.py`](recon/knowledge_graph.py) | - [x] **Headless Playwright Crawler**: Authenticated multi-role browser session traversal capturing client-side SPA requests.<br>- [x] **Trie Path Collapser**: Collapses high-cardinality IDs (`BK-100`, `PNR-NYK789`, UUIDs) into canonical route templates (`/api/v1/bookings/{bookingId}`).<br>- [x] **30–90 Day Log Diffing**: Cross-references discovered code paths with gateway traffic logs.<br>- [x] **Zombie vs. Shadow API Classifier**: Accurately classifies Active, Zombie (dead code), and Shadow APIs (unmapped live traffic).<br>- [x] **App Knowledge Graph**: NetworkX directed property graph mapping endpoint precedence and business object relationships. |

---

## 4. Core Architecture Components

```
├── /gateway          # Deterministic safety proxy, distributed rate limiter, audit logger
│   ├── proxy.py              # Strict default-deny reverse proxy & SSRF canary barrier
│   ├── distributed_state.py  # Atomic Redis Lua script & local atomic rate limiter / circuit breaker
│   └── vault.py              # Synthetic balance vault & multi-tenant persona tokens
├── /recon            # Autonomous discovery & reconnaissance
│   ├── playwright_crawler.py # Headless Playwright multi-role browser crawler
│   ├── trie_collapser.py     # High-cardinality dynamic path parameter normalizer
│   ├── knowledge_graph.py    # NetworkX property graph of travel domain state flows
│   └── ast_extractor.py      # Frontend bundle & route literal extractor
├── /inventory        # Zombie & Shadow API classification
│   ├── classifier.py         # 30-90 day gateway traffic log reconciler
│   └── openapi_exporter.py   # OpenAPI 3.1 exporter with x-dast-* security extensions
├── /executors        # Two-speed vulnerability execution engines
│   ├── fast_lane.py          # Differential two-tenant IDOR (<20s SLA, actual ~0.06s)
│   ├── deep_lane.py          # Stateful multi-step business logic reasoning
│   ├── llm_agent.py          # Dynamic LLM state machine reasoning & attack synthesizer
│   └── seed_library.py       # Travel domain business invariant catalogue
├── /verifier         # Multi-stage semantic oracle & zero false positive engine
│   ├── semantic_oracle.py    # 4-stage validation (Transport -> Schema -> Canary -> Neg Control)
│   ├── severity_engine.py    # Travel financial impact scoring & root-cause deduplication
│   ├── sarif_exporter.py     # OASIS SARIF v2.1.0 standard exporter
│   └── retest_agent.py       # Automated patch verification & auto-close loop
├── /storage          # Enterprise persistence & historical telemetry
│   └── db.py                 # SQLite WAL store for runs, findings, audits, and metrics
├── /dashboard        # Web UI (live metrics, blocked requests, findings)
│   ├── server.py             # FastAPI SOC dashboard server & REST metrics APIs
│   └── templates/index.html  # Real-time security operations center UI
├── /test_target      # Practice multi-agency travel app with planted flaws
│   └── app.py                # Multi-tenant API (BOLA/IDOR, fare tampering, inverted 200, race window)
└── /orchestrator     # Change detection, deploy webhook listener, two-speed dispatcher
    └── pipeline.py           # End-to-end autonomous DAST coordination pipeline
```

---

## 5. Walkthrough & Documentation
- [3-5 Minute Live Demonstration Script](DEMO_SCRIPT.md): Step-by-step presentation script matching live code execution.
- [Consolidated Verification Record](VERIFICATION_RECORD.md): Audit record covering all 3 review rounds and resolved gaps.
