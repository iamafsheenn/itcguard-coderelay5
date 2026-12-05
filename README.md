# ITCGuard — Autonomous Pre-Filing GST IMS & Input Tax Credit Shield
**Code Relay 5.0 (IIT Bhubaneswar) · Web2 Track: Agentic AI & Automation (TrueForge)**

## Overview
ITCGuard is a TrueForge-powered autonomous compliance agent that performs **4-way pre-filing verification** (Purchase Register + GSTN IMS Inbox + Warehouse GRN + Bank Payment UTRs), applies Indian GST compliance policies (`skills/gst-ims-policy/SKILL.md`), executes deterministic rupee checksums inside a Daytona Python sandbox, and pauses for mandatory Human Approval before submitting irreversible IMS status updates or supplier notices.

## Quickstart
1. Generate synthetic datasets: `python data/generate_data.py`
2. Install dependencies: `pip install -r mcp_server/requirements.txt`
3. Start MCP server: `python mcp_server/gst_ims_mcp.py`
4. Launch TrueForge (`npx @truefoundry/trueforge@latest`), import this repository under **Settings → Skills**, connect the MCP endpoint, and enable Human Approval on `submit_ims_decisions` and `send_supplier_notice`.
