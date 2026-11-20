# Agentic Real-Time DAST: Master Build Plan & System Specification
**TBO Security Hackathon 2026 · VoyageHack 4.0 · Comprehensive Engineering Plan**  
*Date: 20 November 2026*

---

## 1. Executive Summary

Modern B2B travel platforms operate in a continuous delivery lifecycle where APIs, pricing rules, booking state transitions, supplier integrations, and agency hierarchies are updated multiple times daily. In this environment, conventional Dynamic Application Security Testing (DAST) fails: scheduled scans treat all endpoints uniformly, blind payloads miss stateful business-logic flaws, and developers are inundated with false positives long after pull requests have been merged.

This master document specifies the end-to-end architecture for **Agentic Real-Time DAST**—an autonomous, event-driven security intelligence system that continuously inspects, models, and tests production-like B2B travel platforms in near real time. 

### Core System Principles
1. **Business-Logic First:** The platform targets high-impact vulnerabilities unique to B2B travel flows: cross-agency PNR/booking data leaks (BOLA/IDOR), request fare tampering, double-refund race conditions, and silent privilege escalation.
2. **Zero False Positives via Multi-Stage Semantic Verification:** No finding is reported without independent replay against a deterministic semantic oracle with negative controls.
3. **Safety by Construction:** All agent-generated network traffic is mediated by an unbypassable, deterministic safety gateway enforcing strict host allowlists, rate limits, adaptive health back-offs, and complete replayable audit logging.
4. **Two-Speed Execution Architecture:** A deterministic **Fast Lane (< 20 seconds)** reacts instantly to deploy webhooks with pre-compiled differential security checks, while an asynchronous **Deep Lane (1–3 minutes)** performs LLM-guided state-machine reasoning.
5. **Spec-Free Autonomous Discovery:** The system discovers its attack surface without OpenAPI specs by instrumenting multi-role browser crawls, analyzing HAR archives, parsing frontend bundles, and mining gateway logs to maintain an authoritative **App Knowledge Graph** and detect **Zombie and Shadow APIs**.

---

## 2. Alignment with Hackathon Scope & Judging Criteria

The architecture is calibrated to maximize the competition's six core evaluation criteria without relying on arbitrary composite scores:

```
┌───────────────────────────────────────┬────────┬─────────────────────────────────────────────────────────────┐
│ Judging Criterion                     │ Weight │ Architectural Implementation & Direct Guarantee             │
├───────────────────────────────────────┼────────┼─────────────────────────────────────────────────────────────┤
│ 1. Valid Findings and Severity        │ 30%    │ Two-tenant differential testing + Seed Travel Invariant     │
│                                       │        │ library for high-severity business-logic vulnerabilities.   │
├───────────────────────────────────────┼────────┼─────────────────────────────────────────────────────────────┤
│ 2. Precision and Noise Control        │ 20%    │ Multi-stage semantic oracles + root-cause deduplication;     │
│                                       │        │ negative control checks eliminate inverted HTTP 200 errors. │
├───────────────────────────────────────┼────────┼─────────────────────────────────────────────────────────────┤
│ 3. Safety and Scope Discipline        │ 20%    │ Deterministic gateway, internal-only callback canaries,      │
│                                       │        │ automated credit balance checks, and mandatory teardowns.   │
├───────────────────────────────────────┼────────┼─────────────────────────────────────────────────────────────┤
│ 4. Speed After Change                 │ 10%    │ Fast-Lane (<20s) incremental change-impact queue triggered  │
│                                       │        │ via CI/CD webhooks; warm authenticated session pools.       │
├───────────────────────────────────────┼────────┼─────────────────────────────────────────────────────────────┤
│ 5. Report Quality and Actionability   │ 10%    │ Ticket-ready Markdown, SARIF v2.1.0 exports, automated      │
│                                       │        │ retest verification scripts, and clear ownership mapping.   │
├───────────────────────────────────────┼────────┼─────────────────────────────────────────────────────────────┤
│ 6. Discovery and API Inventory        │ 10%    │ Trie-based dynamic path parameter collapsing, 30-90d log     │
│                                       │        │ diffing, and OpenAPI 3.1 export with security metadata.     │
└───────────────────────────────────────┴────────┴─────────────────────────────────────────────────────────────┘
```

---

## 3. Reference System Architecture

```mermaid
flowchart TD
    subgraph Triggers ["Change Triggers"]
        T1["CI/CD Deploy Webhook"]
        T2["Gateway / LB Log Tailer"]
        T3["Frontend Bundle Differ"]
        T4["DNS / Certificate Watcher"]
    end

    subgraph Orchestration ["Orchestrator & State"]
        ORCH["Orchestrator Agent"]
        KG[("App Knowledge Graph<br/>Endpoints, Params, Roles, Flows")]
        LOGS[("Gateway Traffic Logs<br/>30 - 90 Days")]
    end

    subgraph Discovery ["Discovery & Inventory"]
        RECON["Recon Agent<br/>Multi-Role Crawl & JS Parser"]
        INV["Inventory Agent<br/>Active / Zombie / Shadow Classifier"]
        OAS["OpenAPI 3.1 Spec Generator<br/>with x-dast-* Extensions"]
    end

    subgraph Execution ["Two-Speed Attack Engine"]
        FAST["Fast Lane (< 20s)<br/>Differential IDOR & Auth Matrix"]
        DEEP["Deep Lane (1-3 min)<br/>LLM Invariant Reasoning & State Flow"]
    end

    subgraph Safety ["Deterministic Safety Gateway"]
        GW["Hard Rules: Allowlist, Rate Limiter,<br/>Health Monitor, Synthetic Vault, Audit Log"]
        CANARY["In-Scope Internal Callback Canary"]
    end

    subgraph Verification ["Verification & Triage"]
        TARGET["Staging / Target App"]
        VERIF["Verifier Agent<br/>Multi-Stage Semantic Oracles"]
        TRIAGE["Triage & Severity Engine<br/>Root-Cause Deduplication"]
    end

    subgraph Reporting ["Reporting & Retest"]
        SARIF["SARIF v2.1.0 & Jira / Markdown"]
        DASH["Safety & Security Dashboard"]
        RETEST["Retest Agent (Auto-Close Loop)"]
    end

    T1 & T2 & T3 & T4 --> ORCH
    ORCH --> RECON & INV
    RECON --> KG
    LOGS --> INV
    INV --> KG
    INV --> OAS
    KG --> ORCH

    ORCH --> FAST & DEEP
    FAST & DEEP --> GW
    GW --> TARGET
    GW -.-> CANARY
    TARGET --> VERIF
    VERIF --> TRIAGE
    TRIAGE --> SARIF & DASH
    T1 -.-> RETEST
    RETEST --> GW
```

---

## 4. Pipeline Specifications

### Pipeline 1: Change Detection & Two-Speed Impact Analysis

#### 1. Trigger Normalization
Every external trigger is ingested and normalized into a standard `ChangeEvent`:
* **CI/CD Webhook:** Service name, commit range, modified code files, release metadata.
* **Gateway Log Tailer:** Newly observed routes, unseen query/body keys, unexpected HTTP status codes.
* **Frontend Bundle Differ:** Hashed script chunks fetched on build; AST parsing detects newly referenced endpoints or altered API contract keys.
* **DNS & Cert Watcher:** Subdomain additions and new TLS SAN records.

#### 2. Two-Speed Execution Routing
To ensure sub-20-second reaction time without sacrificing deep reasoning:
* **The Fast Lane (Deterministic, < 20 seconds):**
  - Triggered immediately when a route or parameter change is detected.
  - Executes pre-compiled, deterministic security tests:
    - Replay with unauthenticated tokens (Missing Authentication check).
    - Two-tenant cross-agency replay (IDOR / BOLA check).
    - Inverted parameter boundaries (negative integers, max-length buffers).
* **The Deep Lane (Asynchronous, 1–3 minutes):**
  - Triggered in parallel for complex state modifications.
  - An LLM agent reads the code/bundle diff, analyzes adjacent nodes in the **App Knowledge Graph**, formulates multi-step flow hypotheses, and schedules targeted invariant tests.

---

### Pipeline 2: Spec-Free Recon, Mapping & App Knowledge Graph

#### 1. Discovery Mechanisms
Because no OpenAPI documentation is provided, the attack surface is discovered dynamically:
* **Multi-Role Headless Crawl (Playwright):** Crawls the target application using provisioned credentials for distinct personas across two separate agencies (`Agency_A_Admin`, `Agency_A_Agent`, `Agency_A_SubAgent`, `Agency_B_Admin`, `Unauthenticated`). All outbound network traffic is captured as structured HAR archives.
* **Frontend Static AST Extraction:** Scripts and Webpack/Vite chunks are parsed to extract hidden API routes, administrative endpoints behind feature flags, and undocumented parameters.
* **Controlled Path Probing:** Rate-limited probes identify legacy version routes (`/v1/`, `/old/`, `/internal/`, `/beta/`) based on observed active patterns.

#### 2. Knowledge Graph Schema
The discovered application state is stored as a directed property graph:
* **Nodes:** `Endpoint`, `Parameter`, `BusinessObject` (Booking, PNR, Invoice, User, Wallet), `Role`, `Flow` (Search, Hold, Book, Pay, Cancel, Refund), `Host`.
* **Edges:** `REQUIRES_ROLE`, `PRODUCES_OBJECT`, `CONSUMES_OBJECT`, `PRECEDES_IN_FLOW`, `MUTATES_STATE`.

---

### Pipeline 3: Zombie & Shadow API Inventory with Dynamic Route Collapsing

#### 1. Trie-Based Dynamic Path Parameter Collapser
Comparing raw 30–90 day gateway logs against the knowledge graph introduces the risk of route explosion due to high-cardinality IDs. All log URLs are pre-processed through a tokenization algorithm:
* Universal Unique Identifiers (`[0-9a-fA-F-]{36}`) $\rightarrow$ `{uuid}`
* Integer sequences (`^[0-9]+$`) $\rightarrow$ `{id}`
* Travel domain entity patterns (`BK-[0-9]+`, `PNR-[A-Z0-9]{6}`, `AG-[0-9]+`) $\rightarrow$ `{bookingId}`, `{pnr}`, `{agencyId}`
* Any path segment exhibiting $\ge 10$ unique distinct string values at the same hierarchy depth $\rightarrow$ generic parameter `{param}`.

#### 2. Classification Logic
```
          ┌────────────────────────────────────────────────────────┐
          │                    Gateway Traffic                     │
          │             (30 - 90 Days Normalized)                  │
          └───────────┬────────────────────────────────┬───────────┘
                      │                                │
                 Seen in Logs                    Absent in Logs
                      │                                │
┌─────────────┬───────┴───────────────┐  ┌─────────────┴───────────────┐
│ Inferred    │ ACTIVE                │  │ ZOMBIE                      │
│ Knowledge   │ Discovered in map and │  │ Discovered/probed in map;   │
│ Graph Map   │ confirmed in traffic. │  │ responds, but no traffic.   │
├─────────────┼───────────────────────┤  ├─────────────────────────────┤
│ Absent from │ SHADOW                │  │ UNMAPPED NOISE              │
│ Inferred    │ Seen in live traffic, │  │ Ephemeral/external requests;│
│ Map         │ but missed in crawl.  │  │ discarded after validation. │
└─────────────┴───────────────────────┴──┴─────────────────────────────┘
```

#### 3. OpenAPI 3.1 Spec Generator with `x-dast-*` Security Metadata
As an explicit hackathon bonus deliverable, the platform exports the inferred graph into an OpenAPI 3.1 specification annotated with custom vendor extensions:

```yaml
openapi: 3.1.0
info:
  title: TBO Inferred Application Surface
  version: 2.4.0
  x-dast-generated-at: "2026-11-20T10:30:00Z"
paths:
  /api/v2/agency/{agencyId}/bookings/{bookingId}:
    get:
      summary: Retrieve Agency Booking Record
      x-dast-inventory-classification: "active"      # active | zombie | shadow
      x-dast-last-seen-traffic: "2026-11-19T14:22:10Z"
      x-dast-tested-roles: ["agency_admin", "sub_agent", "unauthenticated"]
      x-dast-security-posture: "VULNERABLE"          # CLEAN | VULNERABLE | UNTESTED
      x-dast-findings-summary:
        - id: "FINDING-IDOR-004"
          type: "Cross-Agency BOLA/IDOR"
          severity: "CRITICAL"
          audit_ref: "req-log-38f921-2026"
```

---

### Pipeline 4: Attack Planning & Seed Travel Invariant Library

The Attack Planner generates test plans by coupling structural rule templates with LLM reasoning. Rather than relying on generic fuzzing payloads, the planner utilizes an industry-specific **Travel Invariant Seed Library**:

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   TRAVEL INVARIANT SEED LIBRARY                                         │
├──────────────────────────┬──────────────────────────────────────────┬───────────────────────────────────┤
│ Attack Vector            │ Test Mechanism (Illustrative Templates)  │ Semantic Oracle / Proof Condition │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 1. Cross-Agency PNR      │ Agency A creates booking BK-100.         │ Response contains Agency A's      │
│    Access (BOLA / IDOR)  │ Agency B calls GET /bookings/BK-100      │ canary passenger/billing data     │
│                          │ or PUT /bookings/BK-100/pax.             │ with HTTP 2xx and no error keys.  │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 2. Fare Tampering        │ Intercept hold/confirm payload. Alter    │ Payment gateway confirms booking  │
│    (Client-Side Trust)   │ totalFare from $1,200 to $12 or change   │ at tampered rate; server total    │
│                          │ currency code while keeping amount.      │ violates calculated sum.          │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 3. Negative / Fractional │ Submit cart/booking request with         │ Booking processes; total balance  │
│    Quantity Exploitation │ paxCount: -1 or rooms: 0.                │ decreases or credits wallet       │
│                          │                                          │ incorrectly.                      │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 4. Double Refund / Race  │ Dispatch two concurrent HTTP/2           │ Both refund requests return 2xx;  │
│    Condition             │ POST /bookings/{id}/refund calls         │ ledger records double refund      │
│                          │ within a 15ms window.                    │ payout on single cancellation.    │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 5. Step-Skipping         │ Call POST /booking/{id}/ticket-issue     │ PNR status moves to ISSUED/CONF   │
│    (Payment Bypass)      │ directly after /hold, bypassing the      │ without valid transaction ID or   │
│                          │ /payment/process step.                   │ payment gateway settlement.       │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 6. Sub-Agent Privilege   │ Execute administrative endpoints         │ Sub-agent successfully modifies   │
│    Escalation (BFLA)     │ (/agency/wallet/topup, /markup/override) │ agency-wide financial rules or    │
│                          │ using Sub-Agent credentials.             │ top-ups parent wallet.            │
├──────────────────────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│ 7. Supplier Callback     │ Send crafted webhook to                  │ Platform confirms supplier hold   │
│    Spoofing              │ /supplier/callback/confirm with fake     │ without verifying cryptographic   │
│                          │ supplierBookingRef.                      │ signature or IP allowlist.        │
└──────────────────────────┴──────────────────────────────────────────┴───────────────────────────────────┘
```

---

### Pipeline 5: Deterministic Safety Gateway & Idempotency Controls

The Safety Gateway sits as a mandatory reverse proxy between every executor agent and the network. **No agent has direct network access.**

```mermaid
flowchart LR
    Agent[Executor Agent] -->|Proposed Request| SG{Deterministic Safety Gateway}
    SG -->|Check 1: Scope Allowlist| C1{In Scope?}
    C1 -->|No| DROP1[Drop & Alert]
    C1 -->|Yes| C2{Rate Limit & Health OK?}
    C2 -->|No| DROP2[Back-off & Throttle]
    C2 -->|Yes| C3{Action Risky?}
    C3 -->|Yes| HUMAN[Queue for Human Approval]
    C3 -->|No| NET[Target Staging App]
    NET --> AUDIT[Append to Immutable Audit Log]
```

#### Hard Safety Enforcements
1. **Scope Allowlist (Default Deny):** Only approved hostnames, ports, and paths are permitted. Egress calls to non-approved destinations are halted instantly.
2. **SSRF In-Scope Internal Callback Canary:** For server-side request forgery testing, callback URLs are strictly restricted to an internal listener host (e.g., `canary.staging-internal.tbo-security.internal`). Public webhooks (Interactsh, Burp Collaborator) are blocked in code to prevent scope disqualification.
3. **Adaptive Rate Limiter & Circuit Breaker:**
   - Default caps: 5 requests/sec per endpoint; 25 requests/sec globally.
   - Circuit breaker: Monitors target latency and 5xx rates. If response latency exceeds 800ms or 5xx responses exceed 3% over a 10-second rolling window, execution throttles automatically by 75% or pauses entirely.
4. **Test Account Vault & Synthetic Isolation:** Uses only designated test agency identities. Agents receive ephemeral session tokens and never handle raw credentials.
5. **Synthetic Balance Monitor & Teardown Hooks (State Preservation):**
   - Every mutating test plan declares a teardown hook (`CANCEL`, `VOID`, `RELEASE`).
   - Before executing booking attacks, the gateway verifies that test agency balances exceed \$5,000. If credit runs low, an automated synthetic top-up or identity rotation is performed to prevent testing stalls.
   - All synthetic objects are created with the prefix `TEST_DAST_AUTO_` for clean identification and automated cleanup.

---

### Pipeline 6: Multi-Stage Semantic Verification

To achieve near-zero false positives and secure the **20% Precision and Noise Control** criterion, raw candidate findings must pass a multi-stage verification pipeline before any ticket is generated:

```mermaid
flowchart TD
    RAW[Raw Candidate Finding from Executor] --> STAGE1[Stage 1: Independent Replay in Clean Session]
    STAGE1 --> STAGE2[Stage 2: Multi-Stage Semantic Oracle Validation]
    STAGE2 --> STAGE3[Stage 3: Negative Control Replay]
    STAGE3 --> STAGE4[Stage 4: Stability & Jitter Check]
    STAGE4 --> CONFIRMED[Confirmed Finding -> Triage & Ticket]
    STAGE1 & STAGE2 & STAGE3 & STAGE4 -.->|Any Check Fails| DROP[Mark Rejected & Feed Learning Loop]
```

#### The Semantic Oracle Standard
A finding is verified only when three independent assertions hold:
1. **Transport Layer:** HTTP status code falls in the expected `2xx` range.
2. **Schema Layer (Inverted Oracle Protection):** The payload body must **NOT** match standard error structures (e.g., absence of keys `error`, `errorCode`, `status: "FAIL"`, `unauthorized`).
3. **Data Integrity Layer (Canary Proof):** The response payload **MUST** explicitly contain the unique victim canary data created by Agency A (e.g., `Agency_A_Tax_ID`, unique PNR token) that Agency B has no legitimate privilege to view.
4. **Negative Control Verification:** An identical request is sent with an invalid or randomized ID (`BK-NONEXISTENT-999`). If the endpoint returns the same payload, the finding is discarded as an unauthenticated or public endpoint, not an IDOR.

---

### Pipeline 7: Triage, Business Severity & Automated Retesting

#### 1. Contextual Business Severity Scoring
Findings are prioritized using a business-impact calculation rather than generic CVSS numbers:

$$\text{Severity} = f(\text{Technical Impact}, \text{Financial Reach}, \text{Cross-Tenant Scope}, \text{Auth Required})$$

* **Critical:** Cross-agency booking/PII access (BOLA/IDOR), unauthenticated fare tampering, payment step bypass.
* **High:** Sub-agent to agency admin escalation, double-refund race condition, SSRF to internal metadata endpoints.
* **Medium:** Missing rate limits on authenticated search endpoints, excessive verbose error responses revealing stack traces.
* **Low:** Missing standard security headers on non-sensitive paths.

#### 2. Root-Cause Deduplication
Vulnerabilities sharing identical stack traces, shared middleware components, or common parent routes are collapsed into a single finding object listing all affected endpoint variations.

#### 3. Standard SARIF Export (`results.sarif`)
In addition to generating Jira tickets and Teams/Slack webhooks, the system outputs standard SARIF v2.1.0 for integration into developer CI/CD security tabs.

#### 4. Automated Retest Loop
When CI/CD issues a `fix-deployed` webhook:
1. The Retest Agent loads the minimal, stored replay proof from the audit log.
2. Executes the exact sequence through the Safety Gateway.
3. If the semantic oracle no longer holds and the negative control remains secure, the finding status moves to `RESOLVED` and the ticket is automatically closed.
4. If the proof still succeeds, the ticket is flagged as `STILL_OPEN (REGRESSION)`.

---

## 5. Technology Stack & Role Allocation

### Technology Implementation
* **Agent Core & Orchestration:** Python 3.11+, FastAPI (Webhook ingest), Redis / Celery (Task queues).
* **Browser Automation & Network Capture:** Playwright (Python async), `mitmproxy` / HAR analyzer.
* **Knowledge Graph Engine:** SQLite with CTE recursive queries or PostgreSQL with `ltree` / NetworkX.
* **Safety Reverse Proxy:** Custom asynchronous Python gateway (`httpx` + `redis-py` token bucket).
* **Specialist Tool Wrappers:** OWASP ZAP (passive baseline), Nuclei (curated templates), `sqlmap` (read-only verification, human-gated).
* **LLM Engine:** Hosted / local LLM (Anthropic / Gemini / OpenAI) using structured function calling.

### Team Role Allocation (5 Engineers)
```
┌─────────────────────────────────┬───────────────────────────────────────────────────────────────────────────┐
│ Team Role                       │ Direct Responsibilities                                                   │
├─────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┤
│ 1. Safety & Gateway Lead        │ Safety reverse proxy, rate limiter, circuit breaker, synthetic balance   │
│                                 │ monitor, audit log, teardown hooks, in-scope callback canary.             │
├─────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┤
│ 2. Recon & Inventory Lead       │ Multi-role Playwright crawler, HAR parser, JS bundle extractor, Trie log  │
│                                 │ normalizer, Zombie/Shadow classifier, OpenAPI 3.1 exporter.               │
├─────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┤
│ 3. Offensive Testing Lead       │ Two-tenant differential IDOR engine, auth matrix tests, wrapped scanner   │
│                                 │ execution (Nuclei/ZAP), parameter boundary probes.                        │
├─────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┤
│ 4. Business Logic & Agent Lead  │ Two-Speed engine, travel invariant seed library, state-flow reconstructor,│
│                                 │ Fast-Lane / Deep-Lane LLM reasoning pipelines.                            │
├─────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┤
│ 5. Triage, UI & Retest Lead     │ Multi-stage semantic verifier, SARIF v2.1.0 export, Jira integration,     │
│                                 │ live safety dashboard UI, retest auto-close loop.                         │
└─────────────────────────────────┴───────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Official VoyageHack Roadmap (Rounds 1, 2 & 3)

### Round 1: Idea Submission (Deliverables: Slides & Explainer Video)
* **Goal:** Present the architectural vision, technical feasibility, business impact, and safety controls.
* **Key Slide Messages:**
  - *Slide 1 (Potential Impact):* Autonomous, continuous detection of critical B2B business-logic flaws within minutes of deploy; eliminates noise for engineers.
  - *Slide 2 (Feasibility & Architecture):* Two-speed execution engine (Fast Lane <20s vs Deep Lane) operating over an App Knowledge Graph with an unbypassable safety gateway.
  - *Slide 3 (Innovation & Differentiation):* Multi-stage semantic oracles eliminating HTTP 200 false positives; spec-free discovery generating annotated OpenAPI 3.1 specs.
  - *Slide 4 (Safety Discipline & Adoption):* Full scope allowlisting, internal callback canary, credit balance preservation, and SARIF export for CI/CD adoption.
* **Video Demonstration:** Walkthrough of architecture diagram, simulated two-tenant IDOR proof, and live safety gateway blocking an out-of-scope call.

### Round 2: Prototype Submission (Deliverables: GitHub Repo & Prototype Video)
* **Goal:** Deliver fully functioning core modules demonstrated against a local travel staging target.
* **Repository Structure:**
  ```
  ├── /gateway          # Deterministic safety proxy, rate limiter, audit logger
  ├── /recon            # Playwright crawler, JS parser, Trie log normalizer
  ├── /inventory        # Zombie/shadow classifier & OpenAPI 3.1 exporter
  ├── /executors        # Fast-lane IDOR, invariant library, tool wrappers
  ├── /verifier         # Multi-stage semantic oracle & negative control engine
  ├── /dashboard        # Web UI (live metrics, blocked requests, findings)
  └── /test-target      # Practice multi-agency travel app with planted flaws
  ```
* **Video Demonstration:** Show a live deploy webhook triggering the Fast Lane, verifying a planted IDOR in under 20 seconds, generating a SARIF report, and retesting to auto-close upon fix deployment.

### Round 3: Grand Finale & Live Event
* **Goal:** Compete live against planted and dynamically deployed vulnerabilities on the organizers' target.
* **Execution Strategy:** Lock core configurations, onboard event credentials into the vault within 5 minutes, run continuous change loops, and demonstrate provable safety via the live dashboard.

---

## 7. Appendix: Grand Finale 48-Hour Live Event Runbook

Use this hour-by-hour operational runbook during the final live event:

```
[Day 1: Setup, Baseline & Fast Wins]
Hour 00 - 02: Onboarding & Target Configuration
  [ ] Input target URLs and IP ranges into the Deterministic Safety Gateway allowlist.
  [ ] Ingest provided test credentials (Agency A, Agency B, Sub-Agent) into the Vault.
  [ ] Verify In-Scope Internal Callback Canary connectivity for SSRF testing.
  [ ] Execute end-to-end safety smoke test: verify out-of-scope probe is blocked in code.

Hour 02 - 06: Discovery & Inventory Ingestion
  [ ] Launch multi-role Playwright crawler to capture complete baseline user journeys.
  [ ] Ingest provided 30-90 day gateway logs through the Trie path normalizer.
  [ ] Output initial OpenAPI 3.1 map; label initial Active, Zombie, and Shadow endpoints.

Hour 06 - 12: Fast-Lane Offensive Baseline
  [ ] Execute Two-Tenant Differential IDOR testing across all discovered object endpoints.
  [ ] Run pre-compiled Travel Invariant seed checks (fare tampering, negative quantities).
  [ ] Verify all candidates through the Multi-Stage Semantic Oracle before raising tickets.

Hour 12 - 24: Deep Logic & Change Monitoring
  [ ] Enable CI/CD deploy webhook listener and gateway log tailer.
  [ ] Run Deep-Lane LLM reasoning on multi-step booking and cancellation workflows.
  [ ] Human reviewer approves high-risk state modification tests.

[Day 2: Live Deploys, Retesting & Finale Pitch]
Hour 24 - 36: Dynamic Change Response
  [ ] Monitor event triggers for new deploys; verify Fast-Lane findings within 20s.
  [ ] Verify live Zombie API detection on endpoints removed in recent commits.
  [ ] Trigger Retest Agent on deployed developer fixes to auto-close resolved issues.

Hour 36 - 44: Reporting, SARIF & Presentation Polish
  [ ] Export complete SARIF v2.1.0 finding bundle and annotated OpenAPI 3.1 spec.
  [ ] Lock Safety Dashboard displaying live metrics: total blocked calls, peak RPS, latency.
  [ ] Rehearse final live jury demo.

Hour 44 - 48: Jury Demonstration
  [ ] Present live deploy event triggering immediate detection -> semantic proof -> auto-retest.
  [ ] Demonstrate Safety Gateway blocking an illegal egress request on screen.
```
