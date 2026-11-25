# Agentic Real-Time DAST: Live Demo Walkthrough Script
**TBO Security Hackathon 2026 · VoyageHack 4.0 · Presentation & Judge Walkthrough**  
**Duration:** ~3–5 Minutes  
**Demonstrators:** Security Engineering Team  

---

### Demo Pre-Flight Check
Before starting the presentation, open two terminal windows:
- **Terminal 1:** Ready to run `python run_demo.py` (CLI automated verification)
- **Terminal 2:** Running `python -m uvicorn dashboard.server:dashboard_app --port 8000` (Web UI at `http://127.0.0.1:8000`)

---

### [0:00 – 0:45] Phase 1: Problem Context & Safety by Construction

**Speaker (Setting the Stage):**
> *"Judges, modern B2B travel platforms like TBO release code dozens of times a day. Conventional DAST scans take 6 hours, bombard developers with inverted HTTP 200 false positives, and worse—risk taking down production booking flows or depleting agency credit balances.*  
> *Today, we present **Agentic Real-Time DAST**—an event-driven, zero-false-positive security intelligence engine built specifically for multi-tenant B2B travel platforms."*

**Action (Terminal 1):**
Run the live verification runner:
```bash
python run_demo.py
```

**Speaker (Pointing to Terminal Step 1):**
> *"Notice Step 1 in our terminal: before an agent can dispatch a single byte of traffic, it must pass through our **Deterministic Safety Gateway**.  
> Watch this live check: our agent attempted to query an out-of-scope host (`https://unauthorized-leak-site.com`). The gateway dropped it immediately with an **HTTP 403 Forbidden**.  
> Notice that we enforce a strict default-deny allowlist with **no wildcard bypasses**. Any arbitrary `.internal` domain is blocked. Furthermore, we forbid public OAST canaries like Burp Collaborator or Interactsh, keeping all test traffic strictly internal, while preserving synthetic balance vaults."*

---

### [0:45 – 1:30] Phase 2: Spec-Free Discovery & Active Playwright Crawl

**Speaker (Pointing to Step 2 Output):**
> *"Traditional scanners require up-to-date OpenAPI specs, which in fast-moving engineering environments are almost always obsolete.  
> Our system performs **spec-free discovery**. Watch Step 2:  
> Our **Headless Playwright Crawler** automatically traversed the application across four authenticated agency personas (`Agency_A_Admin`, `Agency_A_Agent`, `Agency_B_Admin`, and `Unauthenticated`). It intercepted asynchronous client-side fetch calls and dynamic DOM transitions.  
> To prevent route explosion from high-cardinality IDs like `BK-100` or `PNR-NYK789`, our **Trie Path Collapser** normalized them into canonical route templates like `/api/v1/bookings/{bookingId}`.*  
> *By cross-referencing discovered code paths against 30–90 day gateway traffic logs, our inventory classifier categorizes:
> - **11 Active APIs** (confirmed in code and live traffic)
> - **3 Zombie APIs** (present in code, but zero traffic—prime targets for deprecation)
> - **1 Shadow API** (`/api/v1/shadow/partner-sync`—observed in live traffic but completely unmapped!)"*

---

### [1:30 – 2:30] Phase 3: Fast-Lane Ingestion & Real Finding (<20s SLA)

**Speaker (Pointing to Step 3 & Step 4 Output):**
> *"Now, let's watch what happens when a developer commits code. A CI/CD webhook arrives (`DEPLOY-VOYAGE-PROD-904`).  
> Our system splits execution into a **Two-Speed Architecture**:  
> The **Fast Lane** executed differential two-tenant security checks in **0.08 seconds**—shattering the 20-second hackathon SLA by over 200 times!*  
> *Here is the confirmed finding:  
> **`FINDING-IDOR-001: Cross-Agency BOLA/IDOR`** on `/api/v1/bookings/{bookingId}`.*  
> *Look at the proof standard: To guarantee zero false positives, we generated a **dynamic cryptographic canary nonce** (`CANARY_NONCE_*`) seeded exclusively into Agency A's booking. Agency B's unauthorized admin queried that exact resource, and our **Multi-Stage Semantic Oracle** proved that Agency A's confidential tax ID and canary token leaked across tenant boundaries!"*

---

### [2:30 – 3:15] Phase 4: Zero False Positives — Oracle Rejection of Planted Flaw

**Speaker (Addressing the #1 DAST Pain Point):**
> *"Judges, the biggest flaw in commercial DAST is false positives from inverted schemas—APIs that return `HTTP 200 OK`, but the body actually says `{"status": "FAIL", "error": "Unauthorized"}`. Conventional scanners flag that as a leak.  
> Let's look at how our Semantic Oracle handles that live on our practice target app:  
> We planted a deliberate legacy error endpoint at `/api/v1/invoices/INV-999`. The app returns `HTTP 200 OK` with `status: FAIL`.  
> While blind scanners flag this as a critical IDOR, our **4-Stage Semantic Oracle** immediately rejected it at Stage 2:
> 1. Transport Check: Passed (200 OK)
> 2. Schema Inversion Check: **REJECTED (`INVERTED_ERROR_BODY: status=FAIL`)**  
> Furthermore, Stage 4 runs **Negative Control Replay** with `BK-NONEXISTENT-999`. If a non-existent ID also returns 200, the oracle knows the endpoint is public/unkeyed and discards it.  
> The result: **Absolute Zero False Positives**."*

---

### [3:15 – 4:00] Phase 5: Deep-Lane Reasoning & Automated Retest Loop

**Speaker (Pointing to Step 5 & Step 6):**
> *"In the background, our **Deep Lane** performs autonomous state machine reasoning. Powered by our `LLMStateReasoner`, it analyzes the App Knowledge Graph state precedence:  
> It hypothesized that `/ticket-issue` could be called directly on an unconfirmed hold, proving a **State-Skipping Payment Bypass**, and injected micro-fares to prove **Client-Side Fare Tampering**.*  
> *In Step 5, we export ticket-ready security deliverables:
> - **OASIS SARIF v2.1.0** (`results.sarif`), ready to import into GitHub Advanced Security or Jira.
> - **OpenAPI 3.1** (`openapi_inferred.json`) enriched with `x-dast-*` security metadata.*  
> *Finally, watch Step 6: The developer pushes a patch (`FIX-DEPLOY-905`).  
> Our **Retest Agent** intercepts the event, automatically replays the exact verified exploit sequences, confirms all vulnerabilities are patched, and automatically updates their status to **`RESOLVED`** in our persistent SQLite WAL database."*

---

### [4:00 – 4:30] Conclusion & Dashboard Switch

**Action:** Switch browser window to `http://127.0.0.1:8000` (Impeccable Security Operations Center).

**Speaker (Wrap-Up):**
> *"Everything you just saw is streamed live into our Security Operations Center dashboard:
> - Real-time Fast-Lane latency telemetry
> - Zero-false-positive confirmed findings with expandable oracle proofs
> - Interactive Active/Zombie/Shadow inventory explorer
> - Live gateway audit logs recording every forwarded and dropped packet*  
> *Agentic Real-Time DAST gives travel enterprises continuous, production-safe, spec-free security testing with guaranteed zero noise. Thank you, and we welcome your questions!"*

---

### Quick Reference: Judge Q&A Cheat Sheet

| Question | Answer | Code Location |
|---|---|---|
| *"Is your LLM reasoning real or mocked?"* | *"Real and dynamic. `executors/llm_agent.py` queries live Gemini/OpenAI APIs if keys are set, parses structured JSON hypotheses, and dynamically analyzes knowledge graph endpoints, pricing schemas, and precedence relationships when offline."* | [`executors/llm_agent.py`](executors/llm_agent.py) |
| *"How do you prevent scans from breaking production?"* | *"Deterministic Safety Gateway: Strict default-deny allowlist (no wildcard bypasses), atomic Redis token-bucket rate limiter, 800ms latency circuit breaker, synthetic agency wallet preservation, and automatic cleanup hooks."* | [`gateway/proxy.py`](gateway/proxy.py)<br>[`gateway/distributed_state.py`](gateway/distributed_state.py) |
| *"How do you prove zero false positives?"* | *"4-stage semantic oracle: Transport (2xx) $\rightarrow$ Inverted schema rejection (catches masked 200 errors like `/api/v1/invoices`) $\rightarrow$ Dynamic canary proof (unique run nonce) $\rightarrow$ Negative control replay (`BK-NONEXISTENT-999`)."* | [`verifier/semantic_oracle.py`](verifier/semantic_oracle.py) |
| *"How do you hit the <20s speed requirement?"* | *"Two-speed execution: Pre-compiled differential security tests execute in ~0.06s in the Fast Lane upon receiving CI/CD webhooks, while multi-step state exploration runs asynchronously in the Deep Lane."* | [`orchestrator/pipeline.py`](orchestrator/pipeline.py) |
