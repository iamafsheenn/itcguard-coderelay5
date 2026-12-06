<p align="center">
  <img src="assets/itcguard-banner.svg" alt="ITCGuard Banner" width="100%" />
</p>

<p align="center">
  <strong>Team Athera &middot; Code Relay 5.0 (IIT Bhubaneswar)</strong> &middot; Track: Web2 &mdash; Agentic AI &amp; TrueFoundry<br/>
  <a href="https://drive.google.com/file/d/1ANIq3P7M23u-DliNl3BOP8PRSV_L2dfl/view?usp=sharing"><strong>&raquo; Watch Live Agent Demo (45s End-to-End Run) &laquo;</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Model-Gemini_3.1_Flash--Lite-8A2BE2?style=flat-square&logo=google&logoColor=white" alt="Model" />
  <img src="https://img.shields.io/badge/Platform-TrueForge-06B6D4?style=flat-square&logo=cloud-applications&logoColor=white" alt="Platform" />
  <img src="https://img.shields.io/badge/Runtime-Daytona_Sandbox-10B981?style=flat-square&logo=docker&logoColor=white" alt="Runtime" />
  <img src="https://img.shields.io/badge/Protocol-FastMCP-F59E0B?style=flat-square&logo=fastapi&logoColor=white" alt="Protocol" />
  <img src="https://img.shields.io/badge/Triage-4--Way_Reconciliation-3B82F6?style=flat-square" alt="Triage" />
</p>

---

### &bull; Overview

Millions of enterprise buyers in India lose input tax credit due to **deemed auto-acceptance** on the government's GST Invoice Management System (IMS). If a supplier upload is flawed, delayed, or non-compliant, you absorb the financial error.

**ITCGuard (`itcguard`)** solves this with an autonomous compliance guardrail:

* **Speak or Select:** Run an audit with simple, flexible prompts. Try natural request phrases.
* **Smart Match &amp; Rank:** Cross-reference Purchases, IMS Inbox, GRN, and Bank UTR data with high confidence.
* **Track to Approval:** Secure explicit authorization for actions, never allowing blind writes.

---

### &bull; System Architecture

```mermaid
graph TD
    classDef main fill:#0F172A,stroke:#10B981,stroke-width:2px,color:#E2E8F0;
    classDef process fill:#1E293B,stroke:#38BDF8,stroke-width:1.5px,color:#F1F5F9;
    classDef check fill:#1E293B,stroke:#F59E0B,stroke-width:1.5px,color:#F8FAFC;
    classDef execute fill:#10B981,fill-opacity:0.08,stroke:#10B981,stroke-width:2px,color:#34D399;
    classDef audit fill:#0B0F19,stroke:#64748B,stroke-dasharray: 4;

    A[T-48h Pre-Filing Audit Prompt]:::main
    subgraph Ingestion_Pipeline [1. Ingestion & 503 Self-Healing]
        B[fetch_reconciliation_data]:::process
        B_error{HTTP 503 Timeout}:::check
        B_retry[Retry Snapshot Attempt]:::process
    end
    subgraph Auditor_Triage [2. ComplianceAuditor Triage]
        C[ComplianceAuditor Sub-Agent]:::process
        P1[(Purchase Books)]:::audit
        P2[(GSTN IMS Inbox)]:::audit
        P3[(Warehouse GRNs)]:::audit
        P4[(Bank Payment UTRs)]:::audit
    end
    subgraph Human_Gate [3. Interactive Approval Card]
        D{Review Proposed Decisions?}:::check
        D_accept[Authorize Execution]:::execute
        D_reject[Reject &amp; Halt Process]:::check
    end
    subgraph Execution_Pipeline [4. Output & Live Operations]
        E1[submit_ims_decisions]:::process
        E2[send_supplier_notice]:::process
        F[Generate CFO Action Report]:::execute
    end
    A --> B
    B --> B_error
    B_error -- Yes --> B_retry
    B_retry --> B
    B_error -- No / Resolved --> C
    C --- P1 & P2 & P3 & P4
    C --> D
    D -->|Approve| D_accept
    D -->|Reject| D_reject
    D_accept --> E1 & E2
    E1 & E2 --> F