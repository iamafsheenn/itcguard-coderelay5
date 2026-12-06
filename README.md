<p align='center'>
  <img src='assets/itcguard-banner.svg' alt='ITCGuard &mdash; Autonomous 4-Way GST IMS Reconciliation & ITC Firewall' width='100%' />
</p>

<p align='center'>
  <strong>Team Athera &middot; Code Relay 5.0 (IIT Bhubaneswar)</strong> &middot; Track: Web2 &mdash; Agentic AI &amp; TrueFoundry<br/>
  <a href='https://drive.google.com/file/d/1ANIq3P7M23u-DliNl3BOP8PRSV_L2dfl/view?usp=sharing'><strong>Watch Live Agent Demo (45s End-to-End Run) &rarr;</strong></a>
</p>

---

### The Problem

Under India's **GST Invoice Management System (IMS)**, supplier invoices left unattended in the IMS inbox before GSTR-2B generation face **deemed auto-acceptance**. Accepting an overstated tax amount, an undelivered order, or a defaulting supplier's invoice permanently locks in errors and exposes buyers to Input Tax Credit (ITC) reversals under Section 16(2)(c) and the Supreme Court's *Bhandari Scrap* precedent.

**ITCGuard (itcguard)** automates pre-filing verification at T-48h before return deadlines without giving an LLM blind write access to government portals. Built on **TrueForge** with a **Daytona sandbox**, **FastMCP**, and **Gemini 3.1 Flash-Lite**, it reconciles four internal and external ledgers, recovers automatically from transient GSTN gateway timeouts, enforces Indian GST judicial rules, and pauses for human sign-off before executing any portal mutation or vendor notice.

---

### Execution Architecture

`mermaid
flowchart LR
    A[T-48h Audit Prompt] --> B[gst-ims-mcp<br/>fetch_reconciliation_data]
    B -.->|HTTP 503 Timeout| B
    B --> C[ComplianceAuditor Sub-Agent<br/>4-Way Ledger Join]
    C --> D{Policy & Legal Guardrails}
    D -->|Exact 4-Way Match| E1[ACCEPT &middot; &#8377;1,00,000]
    D -->|IMS Tax > Books| E2[KEEP_PENDING + EN/TA Notice]
    D -->|Missing GRN| E3[KEEP_PENDING]
    D -->|1-Char GSTIN Typo| E4[MANUAL_CA_REVIEW + Evidence Pack]
    E1 & E2 & E3 & E4 --> F[Human Approval Gate]
    F -->|Approved| G[submit_ims_decisions<br/>send_supplier_notice]
    G --> H[<2-Min CFO Action Report]
`

---

### Verified Run Outcomes

| Invoice | Supplier | 4-Way Audit Finding | Decision | Execution Status |
| :--- | :--- | :--- | :---: | :--- |
| INV-101 | Kovai Steel Works | Clean match across Books, IMS, GRN, and Bank UTR | ACCEPT | Processed (&#8377;1,00,000 ITC secured) |
| INV-102 | Madras Logistics Pvt Ltd | IMS GST exceeds Purchase Register | KEEP_PENDING | Bilingual (English + Tamil) Notice Sent |
| INV-103 | Apex Industrial | Warehouse GRN missing (unpaid) | KEEP_PENDING | Blocked from deemed auto-acceptance |
| INV-104 | Sri Balaji Packaging | 1-character GSTIN mismatch (M1Z9 vs M1Z8) | MANUAL_CA_REVIEW | *Bhandari Scrap* hold + *Shaurya Alloys* pack |

#### Engineering Highlights
* **Gateway Timeout Self-Recovery:** Catches simulated 503 Gateway Timeout failures on etch_reconciliation_data, retries automatically, and logs [RECOVERED FROM 503 GATEWAY TIMEOUT] in the CFO audit trail.
* **Domain Policy Skill (skills/gst-ims-policy/SKILL.md):** Encodes Indian GST IMS rules so minor clerical typos trigger CA review and 3-part genuineness evidence bundles (Tax Invoice + GRN + Bank UTR) rather than destructive auto-rejections.
* **Zero Blind Writes:** submit_ims_decisions and send_supplier_notice remain strictly gated behind TrueForge's human approval card until a finance reviewer explicitly authorizes execution.

---

### Repository Layout

```text
itcguard-coderelay5/
├── assets/
│   └── itcguard-banner.svg     # Custom animated 4-way reconciliation header
├── data/
│   ├── generate_data.py        # Synthetic 4-way GST IMS dataset generator
│   ├── purchase_books.csv      # ERP Purchase Register
│   ├── ims_portal_inbox.csv    # GSTN IMS Inbox snapshot
│   └── warehouse_grn.csv       # Physical Goods Receipt Notes
├── mcp_server/
│   ├── gst_ims_mcp.py          # FastMCP server (503 recovery + gated write tools)
│   └── requirements.txt        # Python dependencies
└── skills/
    └── gst-ims-policy/
        └── SKILL.md            # GST IMS compliance rules & legal guardrails
```

---

### Quickstart

```bash
# 1. Generate synthetic 4-way datasets
python data/generate_data.py

# 2. Install dependencies and start the FastMCP server
pip install -r mcp_server/requirements.txt
python mcp_server/gst_ims_mcp.py

# 3. Expose local MCP endpoint via Cloudflare Tunnel
cloudflared tunnel --url http://127.0.0.1:8000

# 4. Launch TrueForge, connect gst-ims-mcp + gst-ims-policy, and run itcguard
npx @truefoundry/trueforge@latest
```


