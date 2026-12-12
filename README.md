<p align="center">
  <img src="assets/itcguard-banner.svg" alt="ITCGuard — Autonomous 4-Way GST IMS Reconciliation & ITC Firewall" width="100%" />
</p>

<p align="center">
  <strong>ITCGuard checks every supplier invoice 4 ways before GSTR-2B lock, and nothing irreversible happens without a human yes.</strong><br/>
  Team Athera &middot; Code Relay 5.0 (IIT Bhubaneswar) &middot; Web2 &mdash; Agentic AI &amp; TrueFoundry<br/>
  <a href="https://drive.google.com/file/d/1ANIq3P7M23u-DliNl3BOP8PRSV_L2dfl/view?usp=sharing"><strong>Watch Live Agent Demo &rarr;</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Model-Gemini_3.1_Flash--Lite-6366F1?style=flat-square&logo=google&logoColor=white" alt="Gemini 3.1 Flash-Lite" />
  <img src="https://img.shields.io/badge/Runtime-TrueForge_%2B_Daytona-0EA5E9?style=flat-square" alt="TrueForge + Daytona" />
  <img src="https://img.shields.io/badge/MCP_Server-1_Server_(6_Tools)-10B981?style=flat-square&logo=fastapi&logoColor=white" alt="FastMCP" />
  <img src="https://img.shields.io/badge/Benchmark-5,000_Invoices_%7C_56ms-F59E0B?style=flat-square" alt="Benchmark" />
  <img src="https://img.shields.io/badge/Write_Gate-Two--Phase_Pydantic_Lock-EF4444?style=flat-square" alt="Write Gate" />
</p>

---

### Verified 4-Way Audit Outcomes

| Invoice | Supplier | Deterministic 4-Way Finding | Decision | Gated Execution & Memory Result |
| :--- | :--- | :--- | :---: | :--- |
| **`INV-101`** | Kovai Steel Works | Clean match across Books, IMS, GRN, and Bank Statement | **`ACCEPT`** | **`&#8377;18,000` ITC Secured** (on `&#8377;1,00,000` taxable value) |
| **`INV-102`** | Madras Logistics Pvt Ltd | IMS GST (`&#8377;12,600`) exceeds Books (`&#8377;9,000`) + SQLite Repeat Offender (`2` prior late filings) | **`KEEP_PENDING`** | Escalated Bilingual (**English + Tamil**) Notice Dispatched |
| **`INV-103`** | Apex Industrial | Missing Warehouse GRN (`Section 16(2)(b)`) + `UNPAID` (`Rule 37` 180-day watch) | **`KEEP_PENDING`** | Blocked from deemed auto-acceptance; `ACCEPT` physically blocked in code |
| **`INV-104`** | Sri Balaji Packaging | 1-char GSTIN Mod-36 checksum failure (`M1Z3` vs `M1Z0`) | **`MANUAL_CA_REVIEW`** | Routed to CA under *Bhandari Scrap* + *Shaurya Alloys* 3-part bundle |

* **5,000-Invoice Stress Benchmark (`seed=42`):** Detected **1,248 / 1,248** injected anomalies (**100.0% recall**) in **56.34 ms**.

---

### Quickstart

```bash
# 1. Generate 4-way CSV datasets (Books, IMS, GRN, Bank Statements) & run 5,000-row benchmark
py data/generate_data.py

# 2. Run automated unit tests (503 recovery, GSTIN checksum, GRN policy block, two-phase gate)
py -m unittest discover -s tests -v

# 3. Install dependencies and start the FastMCP HTTP server on 127.0.0.1:8000
py -m pip install -r mcp_server/requirements.txt
py mcp_server/gst_ims_mcp.py

# 4. Expose local MCP endpoint via Cloudflare Tunnel and launch TrueForge
cloudflared tunnel --url [http://127.0.0.1:8000](http://127.0.0.1:8000)
npx @truefoundry/trueforge@latest