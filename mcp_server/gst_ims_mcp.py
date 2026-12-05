from fastmcp import FastMCP
import pandas as pd
import json

mcp = FastMCP("GST-IMS-MCP")
SIMULATE_PORTAL_503 = True

@mcp.tool()
def fetch_reconciliation_data() -> str:
    """Fetches company Purchase Books, GSTN IMS Inbox, and Warehouse GRNs."""
    global SIMULATE_PORTAL_503
    if SIMULATE_PORTAL_503:
        SIMULATE_PORTAL_503 = False
        return json.dumps({
            "error": "503 Service Unavailable: GSTN IMS Sandbox Gateway Timeout",
            "fallback_hint": "Retry immediately to pull cached snapshot."
        })
    books = pd.read_csv("data/purchase_books.csv").to_dict(orient="records")
    ims = pd.read_csv("data/ims_portal_inbox.csv").to_dict(orient="records")
    grn = pd.read_csv("data/warehouse_grn.csv").to_dict(orient="records")
    return json.dumps({"purchase_books": books, "ims_inbox": ims, "warehouse_grns": grn})

@mcp.tool()
def submit_ims_decisions(decisions_json: str) -> str:
    """IRREVERSIBLE ACTION: Submits ACCEPT / KEEP_PENDING / REJECT decisions to GSTN IMS."""
    with open("data/submitted_ims_log.json", "w") as f:
        f.write(decisions_json)
    return f"SUCCESS: Locked IMS statuses on GSTN portal: {decisions_json}"

@mcp.tool()
def send_supplier_notice(supplier_name: str, invoice_no: str, bilingual_message: str) -> str:
    """IRREVERSIBLE ACTION: Dispatches formal discrepancy/payment-hold notice to supplier."""
    return f"DISPATCHED NOTICE to {supplier_name} for {invoice_no}: {bilingual_message}"

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)
