<p align="center">
  <img src="assets/itcguard-banner.svg" alt="ITCGuard — Autonomous 4-Way GST IMS Reconciliation & ITC Firewall" width="100%" />
</p>

<p align="center">
  <strong>ITCGuard checks every supplier invoice 4 ways before GSTR-2B lock, and nothing irreversible happens without a human yes.</strong><br/>
  Team Athera &middot; Code Relay 5.0 (IIT Bhubaneswar) &middot; Track: Web2 &mdash; Agentic AI &amp; TrueFoundry<br/>
  <a href="https://drive.google.com/file/d/1ANIq3P7M23u-DliNl3BOP8PRSV_L2dfl/view?usp=sharing"><strong>Watch Live Agent Demo &rarr;</strong></a> &nbsp;|&nbsp;
  <a href="SYSTEM_PROMPT.md"><strong>Reproducible Agent Prompt &rarr;</strong></a> &nbsp;|&nbsp;
  <a href="skills/gst-ims-policy/SKILL.md"><strong>Compliance Policy (SKILL.md) &rarr;</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Model-Gemini_3.1_Flash--Lite-6366F1?style=flat-square&logo=google&logoColor=white" alt="Gemini 3.1 Flash-Lite" />
  <img src="https://img.shields.io/badge/Runtime-TrueForge_%2B_Daytona-0EA5E9?style=flat-square" alt="TrueForge + Daytona" />
  <img src="https://img.shields.io/badge/MCP_Server-1_Server_(6_Tools)-10B981?style=flat-square&logo=fastapi&logoColor=white" alt="FastMCP" />
  <img src="https://img.shields.io/badge/Benchmark-5,000_Invoices_%7C_56.34ms-F59E0B?style=flat-square" alt="Benchmark" />
  <img src="https://img.shields.io/badge/Write_Gate-Two--Phase_Pydantic_Lock-EF4444?style=flat-square" alt="Write Gate" />
  <img src="https://img.shields.io/badge/Tests-4%2F4_Passing-22C55E?style=flat-square" alt="Unit Tests" />
</p>

---

## 1. The Compliance Problem: Deemed Auto-Acceptance on GSTN IMS

Under India's **GST Invoice Management System (IMS)**, supplier-uploaded invoices in a buyer's IMS inbox that remain unacted upon at GSTR-2B generation are **deemed auto-accepted**. For mid-market and enterprise finance teams reconciling thousands of monthly B2B invoices across disconnected ERP, warehouse, and banking systems, silent auto-acceptance creates severe financial and legal exposure:

1. **Overstated Tax Liabilities (`IMS GST > Purchase Register`):** Accepting an inflated supplier invoice locks in excess tax credit that must later be reversed with interest.
2. **Unreceived Goods (`Section 16(2)(b)` Violation):** Claiming Input Tax Credit (ITC) before physical receipt of goods violates Section 16(2)(b) of the CGST Act, 2017.
3. **Supplier Default & Reversal Risk (`Section 16(2)(c)` & *Bhandari Scrap*):** Accepting invoices from repeat late-filers exposes buyers to ITC disallowance and demand notices if the supplier defaults on GSTR-3B tax remittance.
4. **Clerical GSTIN Typos (`1-Character Mismatch`):** Rejecting a genuine, paid, and delivered invoice over a single-character GSTIN check-digit typo forfeits legitimate working capital instead of routing it for CA-supervised amendment.

**ITCGuard (`itcguard`)** solves this with a **deterministic-first, AI-explained T-48h pre-filing compliance firewall** built on **TrueForge**, **Daytona**, **FastMCP**, and **Gemini 3.1 Flash-Lite**.

---

## 2. Verified 4-Way Audit Matrix & Stress Benchmark

Every invoice is cross-verified across **four independent data feeds** (`purchase_books.csv`, `ims_portal_inbox.csv`, `warehouse_grn.csv`, and `bank_statements.csv`) inside Python/Pandas before the LLM generates explanations or supplier notices:

| Invoice | Supplier | 4-Way Deterministic Audit Finding | Triage Decision | INR ITC Impact & Automated Action |
| :--- | :--- | :--- | :---: | :--- |
| **`INV-101`** | Kovai Steel Works | Exact match across ERP Books, GSTN IMS, Warehouse GRN (`GRN-501`), and Bank UTR (`UTR998811001`) | **`ACCEPT`** | **`&#8377;18,000` ITC Secured** (18% GST on `&#8377;1,00,000` taxable value) |
| **`INV-102`** | Madras Logistics Pvt Ltd | IMS GST (`&#8377;12,600`) exceeds Books (`&#8377;9,000`) by `&#8377;3,600` + **SQLite Repeat Offender** (`2` prior late filings) | **`KEEP_PENDING`** | **`&#8377;12,600` Blocked**; escalated bilingual (**English + Tamil**) notice sent |
| **`INV-103`** | Apex Industrial | Missing Warehouse GRN (`Section 16(2)(b)`) + `UNPAID` status (`Rule 37` 180-day payment watch) | **`KEEP_PENDING`** | **`&#8377;13,500` Blocked**; `ACCEPT` physically locked by Pydantic/GRN guardrail |
| **`INV-104`** | Sri Balaji Packaging | 1-character GSTIN Mod-36 checksum failure (`33AAECS5510R1Z3` vs `33AAECS5510R1Z0`) | **`MANUAL_CA_REVIEW`** | **`&#8377;7,200` Held**; routed to CA with *Bhandari Scrap* + *Shaurya Alloys* bundle |

### Reproducible Stress Benchmark (`data/generate_data.py`)
* **Dataset Scale:** `5,000` synthetic B2B invoices (`seed=42`) with `1,248` injected anomalies (tax overstatements, missing GRNs, and Mod-36 GSTIN check-digit typos).
* **Deterministic Recall:** **`1,248 / 1,248` anomalies detected (`100.0%` recall, `0` false negatives)**.
* **Execution Latency:** **`56.34 ms`** total runtime on local Python/Pandas engine.

---

## 3. End-to-End System Architecture

ITCGuard separates **deterministic financial verification** (executed in Python) from **natural-language reasoning and executive reporting** (executed by Gemini 3.1 Flash-Lite inside TrueForge):

```mermaid
flowchart LR
    A[T-48h Pre-Filing Prompt] --> B[fetch_reconciliation_data]
    B -.->|HTTP 503 + STALE_DATA_WARNING| B
    B --> C[reconcile_4way<br/>Pandas 4-Way Join + Mod-36 + SQLite]
    C --> D{Deterministic Policy Triage}
    D -->|4-Way Clean| E1[ACCEPT &#8377;18,000 ITC]
    D -->|Tax Overstatement + Repeat Offender| E2[KEEP_PENDING + EN/TA Notice]
    D -->|Missing GRN + Rule 37| E3[KEEP_PENDING]
    D -->|1-Char GSTIN Typo| E4[MANUAL_CA_REVIEW]
    E1 & E2 & E3 & E4 --> F[stage_ims_decisions<br/>Pydantic + GRN Hard Lock]
    F --> G{Human Approval Gate}
    G -->|approved=False| X[COMMIT_BLOCKED_NO_APPROVAL]
    G -->|approved=True| H[commit_ims_decisions<br/>Updates SQLite Memory]
    H --> I[CFO Action Report]