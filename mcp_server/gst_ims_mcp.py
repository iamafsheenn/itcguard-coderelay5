import json
import os
import sqlite3
import uuid
from datetime import datetime
from typing import Literal

import pandas as pd
from fastmcp import FastMCP
from pydantic import BaseModel, Field, ValidationError

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "supplier_history.db")
SNAPSHOT_PATH = os.path.join(DATA_DIR, "last_good_snapshot.json")
AUDIT_LOG_PATH = os.path.join(DATA_DIR, "audit_commit_log.json")

CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

mcp = FastMCP("itcguard-gst-ims")

STATE = {
    "simulate_503_next": True,
    "staged_batches": {},
    "committed_staging_ids": set(),
}


class InvoiceDecisionItem(BaseModel):
    invoice_id: str
    decision: Literal["ACCEPT", "KEEP_PENDING", "MANUAL_CA_REVIEW", "REJECT"]
    reason: str = Field(min_length=3)


class StageBatchRequest(BaseModel):
    decisions: list[InvoiceDecisionItem]


def validate_gstin(gstin: str) -> bool:
    if not isinstance(gstin, str) or len(gstin) != 15:
        return False
    if any(ch not in CHARSET for ch in gstin):
        return False
    total = 0
    for idx, ch in enumerate(gstin[:14]):
        val = CHARSET.index(ch)
        factor = 1 if idx % 2 == 0 else 2
        prod = val * factor
        total += (prod // 36) + (prod % 36)
    expected = CHARSET[(36 - (total % 36)) % 36]
    return expected == gstin[14]


def init_memory_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS supplier_history (
            supplier_gstin TEXT PRIMARY KEY,
            supplier_name TEXT NOT NULL,
            late_filing_count INTEGER DEFAULT 0,
            past_discrepancy_count INTEGER DEFAULT 0,
            last_audit_decision TEXT,
            updated_at TEXT
        )
        """
    )
    cur.execute(
        """
        INSERT OR IGNORE INTO supplier_history
        (supplier_gstin, supplier_name, late_filing_count, past_discrepancy_count, last_audit_decision, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            "33AABCM8821P1Z4",
            "Madras Logistics Pvt Ltd",
            2,
            1,
            "KEEP_PENDING",
            "2026-10-18T10:00:00Z",
        ),
    )
    conn.commit()
    conn.close()


init_memory_db()


def load_4way_frames(data_dir: str = DATA_DIR) -> dict[str, pd.DataFrame]:
    return {
        "books": pd.read_csv(os.path.join(data_dir, "purchase_books.csv"), dtype=str),
        "ims": pd.read_csv(os.path.join(data_dir, "ims_portal_inbox.csv"), dtype=str),
        "grn": pd.read_csv(os.path.join(data_dir, "warehouse_grn.csv"), dtype=str),
        "bank": pd.read_csv(os.path.join(data_dir, "bank_statements.csv"), dtype=str),
    }


@mcp.tool()
def reset_demo_state() -> str:
    """Resets the 503 gateway trigger, staging cache, and SQLite memory to initial demo baseline."""
    STATE["simulate_503_next"] = True
    STATE["staged_batches"] = {}
    STATE["committed_staging_ids"] = set()
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_memory_db()
    return json.dumps(
        {
            "status": "RESET_OK",
            "simulate_503_next": True,
            "memory_seeded": "Madras Logistics Pvt Ltd (late_filing_count=2)",
        },
        indent=2,
    )


@mcp.tool()
def fetch_reconciliation_data() -> str:
    """
    Fetches 4-way GST IMS data (Purchase Books, GSTN IMS Inbox, Warehouse GRNs, Bank Statements).
    Simulates an HTTP 503 Gateway Timeout on the initial call and falls back to the last good snapshot
    with STALE_DATA_WARNING until retried.
    """
    frames = load_4way_frames()
    live_payload = {
        "purchase_books": frames["books"].to_dict(orient="records"),
        "ims_portal_inbox": frames["ims"].to_dict(orient="records"),
        "warehouse_grn": frames["grn"].to_dict(orient="records"),
        "bank_statements": frames["bank"].to_dict(orient="records"),
    }

    if not os.path.exists(SNAPSHOT_PATH):
        with open(SNAPSHOT_PATH, "w", encoding="utf-8") as f:
            json.dump(
                {"snapshot_timestamp": "2026-12-10T18:30:00Z", "data": live_payload},
                f,
                indent=2,
            )

    if STATE["simulate_503_next"]:
        STATE["simulate_503_next"] = False
        with open(SNAPSHOT_PATH, "r", encoding="utf-8") as f:
            cached = json.load(f)
        return json.dumps(
            {
                "http_status": 503,
                "error": "HTTP 503 Service Unavailable — GSTN IMS Gateway Timeout",
                "warning": "STALE_DATA_WARNING: Returning cached snapshot; write operations suspended until live retry succeeds.",
                "snapshot_timestamp": cached["snapshot_timestamp"],
                "cached_data": cached["data"],
                "retry_instruction": "Call fetch_reconciliation_data again immediately to fetch live portal records.",
            },
            indent=2,
        )

    with open(SNAPSHOT_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"snapshot_timestamp": datetime.utcnow().isoformat() + "Z", "data": live_payload},
            f,
            indent=2,
        )

    return json.dumps(
        {
            "http_status": 200,
            "recovery_status": "RECOVERED FROM 503 GATEWAY TIMEOUT — LIVE 4-WAY DATA LOADED",
            "record_counts": {k: len(v) for k, v in live_payload.items()},
            "data": live_payload,
        },
        indent=2,
    )


def run_4way_engine(
    frames: dict[str, pd.DataFrame],
    filing_reference_date: str = "2026-12-12",
    db_path: str = DB_PATH,
) -> dict:
    """Core deterministic Pandas 4-way reconciliation engine with deduplication and Rule 37 day arithmetic."""
    books_raw = frames["books"].copy()
    ims_raw = frames["ims"].copy()
    grn_raw = frames["grn"].copy()
    bank_raw = frames["bank"].copy()

    # Deduplicate each ledger on (supplier_gstin, invoice_id) / invoice_id so duplicates never double-count ITC
    books_dup_ids = books_raw.loc[books_raw.duplicated(subset=["invoice_id"], keep="first"), "invoice_id"].tolist()
    ims_dup_ids = ims_raw.loc[ims_raw.duplicated(subset=["invoice_id"], keep="first"), "invoice_id"].tolist()
    duplicate_invoices_dropped = sorted(set(books_dup_ids + ims_dup_ids))

    books = books_raw.drop_duplicates(subset=["invoice_id"], keep="first")
    ims = ims_raw.drop_duplicates(subset=["invoice_id"], keep="first")
    grn = grn_raw.drop_duplicates(subset=["invoice_id"], keep="first")
    bank = bank_raw.drop_duplicates(subset=["invoice_id"], keep="first")

    merged = (
        books.merge(ims, on="invoice_id", suffixes=("_books", "_ims"), how="outer")
        .merge(grn, on="invoice_id", how="left")
        .merge(bank, on="invoice_id", how="left")
    )

    ref_dt = pd.to_datetime(filing_reference_date)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    results = []
    itc_protected_inr = 0.0
    itc_blocked_inr = 0.0
    itc_manual_review_inr = 0.0

    for _, row in merged.iterrows():
        inv_id = row["invoice_id"]
        supplier = row.get("supplier_name_books") or row.get("supplier_name_ims") or "Unknown"
        books_gstin = str(row.get("supplier_gstin_books", "")).strip()
        ims_gstin = str(row.get("supplier_gstin_ims", "")).strip()

        books_gst = float(row.get("gst_amount") or 0.0)
        ims_gst = float(row.get("ims_gst_amount") or 0.0)
        has_grn = pd.notna(row.get("grn_id")) and str(row.get("qc_status")) == "PASSED"
        bank_cleared = pd.notna(row.get("bank_status")) and str(row.get("bank_status")) == "CLEARED"
        payment_status = str(row.get("payment_status") or "UNPAID")

        inv_date_str = str(row.get("invoice_date") or "").strip()
        days_elapsed = None
        rule37_breach = False
        if inv_date_str and inv_date_str != "nan":
            days_elapsed = int((ref_dt - pd.to_datetime(inv_date_str)).days)
            rule37_breach = (days_elapsed > 180) and (payment_status != "PAID")

        books_gstin_valid = validate_gstin(books_gstin)
        ims_gstin_valid = validate_gstin(ims_gstin)

        cur.execute(
            "SELECT late_filing_count, past_discrepancy_count, last_audit_decision FROM supplier_history WHERE supplier_gstin = ?",
            (books_gstin,),
        )
        hist = cur.fetchone()
        late_filings = hist[0] if hist else 0
        past_discrepancies = hist[1] if hist else 0
        prior_decision = hist[2] if hist else None
        repeat_offender = (late_filings >= 2) or (past_discrepancies >= 1)

        reasons = []
        if inv_id in duplicate_invoices_dropped:
            reasons.append("Duplicate ledger row deduplicated before ITC aggregation (zero double-counting).")

        if not ims_gstin_valid or books_gstin != ims_gstin:
            decision = "MANUAL_CA_REVIEW"
            itc_manual_review_inr += books_gst
            reasons.append(
                f"GSTIN mismatch/checksum failure: Books={books_gstin} (valid={books_gstin_valid}) vs IMS={ims_gstin} (valid={ims_gstin_valid})."
            )
            reasons.append(
                "Route to CA for clerical amendment under Bhandari Scrap & Shaurya Alloys genuineness evidence bundle."
            )
        elif not has_grn:
            decision = "KEEP_PENDING"
            itc_blocked_inr += ims_gst
            reasons.append("Section 16(2)(b) violation: Missing Warehouse GRN (goods not physically received).")
            if rule37_breach:
                reasons.append(
                    f"RULE_37_180_DAY_BREACH: {days_elapsed} days elapsed since {inv_date_str} (>180 days) with status {payment_status}; mandatory ITC reversal watch."
                )
            elif payment_status == "UNPAID":
                reasons.append(
                    f"Rule 37 watch: Invoice is UNPAID ({days_elapsed} days elapsed; 180-day statutory limit)."
                )
        elif rule37_breach:
            decision = "KEEP_PENDING"
            itc_blocked_inr += ims_gst
            reasons.append(
                f"RULE_37_180_DAY_BREACH: {days_elapsed} days elapsed since {inv_date_str} (>180 days) with status {payment_status}."
            )
        elif abs(ims_gst - books_gst) > 0.01:
            decision = "KEEP_PENDING"
            itc_blocked_inr += ims_gst
            diff = ims_gst - books_gst
            reasons.append(
                f"Tax discrepancy: IMS GST (Rs.{ims_gst:,.2f}) exceeds Purchase Books GST (Rs.{books_gst:,.2f}) by Rs.{diff:,.2f}."
            )
            if repeat_offender:
                reasons.append(
                    f"MEMORY ALERT: Repeat offender ({late_filings} prior late filings, {past_discrepancies} past discrepancies; last={prior_decision}). Escalate notice priority."
                )
        elif not bank_cleared:
            decision = "KEEP_PENDING"
            itc_blocked_inr += ims_gst
            reasons.append("Bank UTR not cleared in bank_statements.csv.")
        else:
            decision = "ACCEPT"
            itc_protected_inr += books_gst
            reasons.append(
                f"Clean 4-way match (Books, IMS, GRN={row.get('grn_id')}, UTR={row.get('utr_reference_bank') or row.get('utr_reference_books')})."
            )
            if repeat_offender:
                reasons.append(
                    f"MEMORY NOTE: Supplier has {late_filings} prior late filings (last={prior_decision}); monitor GSTR-3B filing under Rule 37A."
                )

        results.append(
            {
                "invoice_id": inv_id,
                "supplier_name": supplier,
                "books_gstin": books_gstin,
                "ims_gstin": ims_gstin,
                "ims_gstin_checksum_valid": ims_gstin_valid,
                "books_itc_inr": books_gst,
                "ims_itc_inr": ims_gst,
                "has_grn": has_grn,
                "bank_cleared": bank_cleared,
                "days_elapsed": days_elapsed,
                "rule37_180_day_breach": rule37_breach,
                "memory_late_filings": late_filings,
                "memory_repeat_offender": repeat_offender,
                "recommended_decision": decision,
                "reasons": reasons,
            }
        )

    conn.close()

    return {
        "engine": "ITCGuard Deterministic Pandas 4-Way Engine",
        "filing_reference_date": filing_reference_date,
        "summary_metrics": {
            "total_invoices": len(results),
            "duplicate_invoices_dropped": duplicate_invoices_dropped,
            "itc_protected_accept_inr": itc_protected_inr,
            "itc_blocked_pending_inr": itc_blocked_inr,
            "itc_manual_ca_review_inr": itc_manual_review_inr,
        },
        "invoice_results": results,
    }


@mcp.tool()
def reconcile_4way() -> str:
    """
    Runs deterministic Pandas 4-way join across Purchase Books, IMS Inbox, Warehouse GRNs, and Bank Statements.
    Validates Indian GSTIN Mod-36 checksums, Section 16(2) physical receipt, Rule 37 180-day payment status,
    duplicate invoice deduplication, SQLite repeat-offender history, and computes exact ITC amounts in INR.
    """
    frames = load_4way_frames()
    return json.dumps(run_4way_engine(frames), indent=2)


@mcp.tool()
def stage_ims_decisions(decisions_json: str) -> str:
    """
    Phase 1 of Human-in-the-Loop Write Gate.
    Validates proposed decisions with Pydantic, enforces hard policy rules (blocks ACCEPT if GRN is missing),
    and returns a unique staging_id required for commit_ims_decisions.
    """
    try:
        raw = json.loads(decisions_json)
        if isinstance(raw, list):
            raw = {"decisions": raw}
        batch = StageBatchRequest(**raw)
    except (json.JSONDecodeError, ValidationError) as e:
        return json.dumps({"status": "STAGE_REJECTED", "error": str(e)}, indent=2)

    frames = load_4way_frames()
    grn_valid_invoices = set(
        frames["grn"].loc[frames["grn"]["qc_status"] == "PASSED", "invoice_id"].tolist()
    )

    for item in batch.decisions:
        if item.decision == "ACCEPT" and item.invoice_id not in grn_valid_invoices:
            return json.dumps(
                {
                    "status": "POLICY_VIOLATION_BLOCKED",
                    "blocked_invoice": item.invoice_id,
                    "reason": "Section 16(2)(b) Hard Block: Cannot stage ACCEPT for an invoice without a passed Warehouse GRN.",
                },
                indent=2,
            )

    staging_id = f"STG-{uuid.uuid4().hex[:8].upper()}"
    staged_records = [item.model_dump() for item in batch.decisions]
    STATE["staged_batches"][staging_id] = {
        "created_at": datetime.utcnow().isoformat() + "Z",
        "decisions": staged_records,
    }

    return json.dumps(
        {
            "status": "STAGED_AWAITING_HUMAN_APPROVAL",
            "staging_id": staging_id,
            "staged_count": len(staged_records),
            "diff_preview": staged_records,
            "next_step": "Ask the human user for explicit confirmation, then call commit_ims_decisions(staging_id, approved=True).",
        },
        indent=2,
    )


@mcp.tool()
def commit_ims_decisions(staging_id: str, approved: bool = False) -> str:
    """
    Phase 2 of Human-in-the-Loop Write Gate.
    Refuses execution unless staging_id exists AND approved=True is explicitly passed.
    Updates SQLite supplier_history memory upon commit so subsequent runs reflect past decisions.
    """
    if not approved:
        return json.dumps(
            {
                "status": "COMMIT_BLOCKED_NO_APPROVAL",
                "reason": "Human approval gate active: approved=True is required before mutating GSTN IMS decisions.",
            },
            indent=2,
        )

    if staging_id not in STATE["staged_batches"]:
        return json.dumps(
            {
                "status": "COMMIT_BLOCKED_INVALID_STAGING_ID",
                "reason": f"Staging ID '{staging_id}' not found. Decisions must pass stage_ims_decisions first.",
            },
            indent=2,
        )

    batch = STATE["staged_batches"].pop(staging_id)
    STATE["committed_staging_ids"].add(staging_id)
    frames = load_4way_frames()
    books_map = frames["books"].drop_duplicates(subset=["invoice_id"]).set_index("invoice_id").to_dict(orient="index")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    now_iso = datetime.utcnow().isoformat() + "Z"

    for item in batch["decisions"]:
        inv_id = item["invoice_id"]
        dec = item["decision"]
        if inv_id in books_map:
            gstin = books_map[inv_id]["supplier_gstin"]
            name = books_map[inv_id]["supplier_name"]
            inc_disc = 1 if dec in ("KEEP_PENDING", "MANUAL_CA_REVIEW", "REJECT") else 0
            cur.execute(
                """
                INSERT INTO supplier_history (supplier_gstin, supplier_name, late_filing_count, past_discrepancy_count, last_audit_decision, updated_at)
                VALUES (?, ?, 0, ?, ?, ?)
                ON CONFLICT(supplier_gstin) DO UPDATE SET
                    past_discrepancy_count = past_discrepancy_count + excluded.past_discrepancy_count,
                    last_audit_decision = excluded.last_audit_decision,
                    updated_at = excluded.updated_at
                """,
                (gstin, name, inc_disc, dec, now_iso),
            )

    conn.commit()
    conn.close()

    commit_record = {
        "status": "COMMITTED_TO_IMS_AND_MEMORY",
        "staging_id": staging_id,
        "committed_at": now_iso,
        "decisions": batch["decisions"],
    }
    with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(commit_record, f, indent=2)

    return json.dumps(commit_record, indent=2)


@mcp.tool()
def send_supplier_notice(
    invoice_id: str,
    supplier_name: str,
    language_mode: str,
    message_body: str,
    staging_id: str = "",
    approved: bool = False,
) -> str:
    """
    Dispatches a bilingual (English + Tamil) discrepancy notice to a supplier for KEEP_PENDING invoices.
    Enforces a code-level human approval gate: refuses dispatch unless approved=True on a committed staging_id.
    """
    if not approved or staging_id not in STATE["committed_staging_ids"]:
        return json.dumps(
            {
                "status": "NOTICE_BLOCKED_NO_APPROVAL",
                "invoice_id": invoice_id,
                "reason": "External supplier notice gate active: requires approved=True and a committed staging_id.",
            },
            indent=2,
        )

    return json.dumps(
        {
            "status": "NOTICE_DISPATCHED",
            "staging_id": staging_id,
            "invoice_id": invoice_id,
            "supplier_name": supplier_name,
            "language_mode": language_mode,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "preview": message_body[:240],
        },
        indent=2,
    )


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8000)
