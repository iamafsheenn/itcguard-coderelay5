<p align="center">
  <img src="assets/itcguard-banner.svg" alt="ITCGuard — Autonomous 4-Way GST IMS Reconciliation & ITC Firewall" width="100%" />
</p>

<p align="center">
  <strong>Team Athera &middot; Code Relay 5.0 (IIT Bhubaneswar)</strong> &middot; Track: Web2 &mdash; Agentic AI &amp; TrueFoundry<br/>
  <a href="https://drive.google.com/file/d/1ANIq3P7M23u-DliNl3BOP8PRSV_L2dfl/view?usp=sharing"><strong>Watch Live Agent Demo (45s End-to-End Run) &rarr;</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Model-Gemini_3.1_Flash--Lite-6366F1?style=flat-square&logo=google&logoColor=white" alt="Gemini 3.1 Flash-Lite" />
  <img src="https://img.shields.io/badge/Runtime-TrueForge_%2B_Daytona-0EA5E9?style=flat-square" alt="TrueForge + Daytona" />
  <img src="https://img.shields.io/badge/MCP_Server-FastMCP_(3_Tools)-10B981?style=flat-square&logo=fastapi&logoColor=white" alt="FastMCP" />
  <img src="https://img.shields.io/badge/Compliance-GST_IMS_4--Way_Audit-F59E0B?style=flat-square" alt="GST IMS 4-Way Audit" />
  <img src="https://img.shields.io/badge/Safety-Human_Approval_Gate-EF4444?style=flat-square" alt="Human Approval Gate" />
</p>

---

### Why ITCGuard Exists

Under India's **GST Invoice Management System (IMS)**, supplier invoices left unattended in a buyer's IMS inbox before GSTR-2B generation face **deemed auto-acceptance**. Accepting an overstated tax liability, an undelivered order, or a defaulting supplier's invoice permanently locks in reporting errors and exposes enterprises to Input Tax Credit (ITC) reversals under **Section 16(2)(c)** and the Supreme Court's ***Bhandari Scrap*** precedent.

**ITCGuard (`itcguard`)** operates as a **T-48h pre-filing compliance firewall** built on **TrueForge** with a **Daytona sandbox**, **FastMCP**, and **Gemini 3.1 Flash-Lite**:

* **4-Way Ledger Reconciliation:** Joins ERP Purchase Books, GSTN IMS Inbox snapshots, Warehouse Goods Receipt Notes (GRNs), and Bank Payment UTRs in a single pass.
* **Resilient API Recovery:** Automatically catches transient `503 Gateway Timeout` failures during portal ingestion, retries cleanly, and logs `[RECOVERED FROM 503 GATEWAY TIMEOUT]` in the executive report.
* **Judicial & Domain Guardrails (`SKILL.md`):** Distinguishes genuine clerical typos (e.g., 1-character GSTIN mismatch routed to `MANUAL_CA_REVIEW` with a 3-part *Shaurya Alloys* genuineness bundle) from tax overstatements and missing deliveries.
* **Zero Blind Portal Writes:** Enforces a strict human-in-the-loop approval gate before `submit_ims_decisions` or `send_supplier_notice` can execute.

---

### End-to-End Architecture

```mermaid
flowchart LR
    A[T-48h Audit Prompt] --> B[gst-ims-mcp<br/>fetch_reconciliation_data]
    B -.->|HTTP 503 Timeout| B
    B --> C[ComplianceAuditor Sub-Agent<br/>4-Way Ledger Join]
    C --> D{Policy & Legal Guardrails<br/>SKILL.md}
    D -->|Exact 4-Way Match| E1[ACCEPT &middot; &#8377;1,00,000]
    D -->|IMS Tax > Books| E2[KEEP_PENDING + EN/TA Notice]
    D -->|Missing GRN| E3[KEEP_PENDING]
    D -->|1-Char GSTIN Typo| E4[MANUAL_CA_REVIEW + Evidence Pack]
    E1 & E2 & E3 & E4 --> F[Human Approval Gate]
    F -->|Approved| G[submit_ims_decisions<br/>send_supplier_notice]
    G --> H[&lt;2-Min CFO Action Report]