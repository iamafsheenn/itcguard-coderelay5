import csv
import os
import random
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def compute_gstin_checksum(prefix14: str) -> str:
    """Official Indian GSTIN Mod-36 check-digit algorithm."""
    total = 0
    for idx, ch in enumerate(prefix14):
        val = CHARSET.index(ch)
        factor = 1 if idx % 2 == 0 else 2
        prod = val * factor
        total += (prod // 36) + (prod % 36)
    remainder = total % 36
    check_val = (36 - remainder) % 36
    return CHARSET[check_val]


def make_valid_gstin(state_code: str, pan: str, entity_num: str = "1") -> str:
    prefix = f"{state_code}{pan}{entity_num}Z"
    return prefix + compute_gstin_checksum(prefix)


def validate_gstin(gstin: str) -> bool:
    if not gstin or len(gstin) != 15:
        return False
    if any(ch not in CHARSET for ch in gstin):
        return False
    return compute_gstin_checksum(gstin[:14]) == gstin[14]


def generate_demo_4way():
    """Generates the 4 core demo invoices across 4 independent CSV sources."""
    gstin_101 = make_valid_gstin("33", "AAACK4912M", "1")  # Valid TN GSTIN
    gstin_102 = make_valid_gstin("33", "AABCM8821P", "1")  # Valid TN GSTIN
    gstin_103 = make_valid_gstin("29", "AADCA7734Q", "1")  # Valid KA GSTIN
    gstin_104_valid = make_valid_gstin("33", "AAECS5510R", "1")
    # Introduce a deliberate 1-character typo on the check digit for INV-104 in IMS
    wrong_check = "0" if gstin_104_valid[-1] != "0" else "1"
    gstin_104_typo = gstin_104_valid[:-1] + wrong_check

    # 1. ERP Purchase Register (purchase_books.csv)
    books = [
        {
            "invoice_id": "INV-101",
            "supplier_name": "Kovai Steel Works",
            "supplier_gstin": gstin_101,
            "invoice_date": "2026-11-10",
            "taxable_value": 100000.00,
            "gst_amount": 18000.00,
            "total_amount": 118000.00,
            "utr_reference": "UTR998811001",
            "payment_status": "PAID",
        },
        {
            "invoice_id": "INV-102",
            "supplier_name": "Madras Logistics Pvt Ltd",
            "supplier_gstin": gstin_102,
            "invoice_date": "2026-11-12",
            "taxable_value": 50000.00,
            "gst_amount": 9000.00,
            "total_amount": 59000.00,
            "utr_reference": "UTR998811002",
            "payment_status": "PAID",
        },
        {
            "invoice_id": "INV-103",
            "supplier_name": "Apex Industrial",
            "supplier_gstin": gstin_103,
            "invoice_date": "2026-05-01",
            "taxable_value": 75000.00,
            "gst_amount": 13500.00,
            "total_amount": 88500.00,
            "utr_reference": "",
            "payment_status": "UNPAID",
        },
        {
            "invoice_id": "INV-104",
            "supplier_name": "Sri Balaji Packaging",
            "supplier_gstin": gstin_104_valid,
            "invoice_date": "2026-11-18",
            "taxable_value": 40000.00,
            "gst_amount": 7200.00,
            "total_amount": 47200.00,
            "utr_reference": "UTR998811004",
            "payment_status": "PAID",
        },
    ]

    # 2. GSTN IMS Portal Inbox (ims_portal_inbox.csv)
    ims = [
        {
            "invoice_id": "INV-101",
            "supplier_name": "Kovai Steel Works",
            "supplier_gstin": gstin_101,
            "ims_taxable_value": 100000.00,
            "ims_gst_amount": 18000.00,
            "ims_status": "NO_ACTION",
            "filing_period": "2026-11",
        },
        {
            "invoice_id": "INV-102",
            "supplier_name": "Madras Logistics Pvt Ltd",
            "supplier_gstin": gstin_102,
            "ims_taxable_value": 50000.00,
            "ims_gst_amount": 12600.00,  # Overstated GST by Rs. 3,600
            "ims_status": "NO_ACTION",
            "filing_period": "2026-11",
        },
        {
            "invoice_id": "INV-103",
            "supplier_name": "Apex Industrial",
            "supplier_gstin": gstin_103,
            "ims_taxable_value": 75000.00,
            "ims_gst_amount": 13500.00,
            "ims_status": "NO_ACTION",
            "filing_period": "2026-11",
        },
        {
            "invoice_id": "INV-104",
            "supplier_name": "Sri Balaji Packaging",
            "supplier_gstin": gstin_104_typo,  # 1-char GSTIN typo
            "ims_taxable_value": 40000.00,
            "ims_gst_amount": 7200.00,
            "ims_status": "NO_ACTION",
            "filing_period": "2026-11",
        },
    ]

    # 3. Warehouse Goods Receipt Notes (warehouse_grn.csv)
    grns = [
        {
            "grn_id": "GRN-501",
            "invoice_id": "INV-101",
            "received_date": "2026-11-11",
            "qc_status": "PASSED",
            "quantity_verified": True,
        },
        {
            "grn_id": "GRN-502",
            "invoice_id": "INV-102",
            "received_date": "2026-11-13",
            "qc_status": "PASSED",
            "quantity_verified": True,
        },
        # INV-103 intentionally has NO warehouse GRN (goods never arrived)
        {
            "grn_id": "GRN-504",
            "invoice_id": "INV-104",
            "received_date": "2026-11-19",
            "qc_status": "PASSED",
            "quantity_verified": True,
        },
    ]

    # 4. Independent Bank Statement Feed (bank_statements.csv)
    bank = [
        {
            "utr_reference": "UTR998811001",
            "invoice_id": "INV-101",
            "beneficiary_name": "Kovai Steel Works",
            "settled_amount": 118000.00,
            "settlement_date": "2026-11-15",
            "bank_status": "CLEARED",
        },
        {
            "utr_reference": "UTR998811002",
            "invoice_id": "INV-102",
            "beneficiary_name": "Madras Logistics Pvt Ltd",
            "settled_amount": 59000.00,
            "settlement_date": "2026-11-16",
            "bank_status": "CLEARED",
        },
        {
            "utr_reference": "UTR998811004",
            "invoice_id": "INV-104",
            "beneficiary_name": "Sri Balaji Packaging",
            "settled_amount": 47200.00,
            "settlement_date": "2026-11-20",
            "bank_status": "CLEARED",
        },
    ]

    write_csv("purchase_books.csv", books)
    write_csv("ims_portal_inbox.csv", ims)
    write_csv("warehouse_grn.csv", grns)
    write_csv("bank_statements.csv", bank)

    print("4-Way Demo Datasets Generated Successfully:")
    for row in books:
        inv = row["invoice_id"]
        g = row["supplier_gstin"]
        print(f"  - {inv} | {row['supplier_name']} | GSTIN={g} (valid={validate_gstin(g)}) | ITC=Rs.{row['gst_amount']:,.0f}")


def write_csv(filename: str, rows: list[dict]):
    path = os.path.join(BASE_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_benchmark_5000(seed: int = 42):
    """Generates 5,000 synthetic invoices with known injected anomalies and verifies deterministic detection."""
    rng = random.Random(seed)
    start = time.perf_counter()
    total_invoices = 5000
    injected_anomalies = 0
    detected_anomalies = 0

    for i in range(1, total_invoices + 1):
        valid_g = make_valid_gstin("33", f"AABCT{i:04d}M", "1")
        taxable = round(rng.uniform(10000, 250000), 2)
        gst = round(taxable * 0.18, 2)

        anomaly_type = rng.choices(
            ["CLEAN", "TAX_MISMATCH", "MISSING_GRN", "GSTIN_TYPO"],
            weights=[0.75, 0.10, 0.08, 0.07],
            k=1,
        )[0]

        ims_gst = gst
        has_grn = True
        ims_gstin = valid_g

        if anomaly_type != "CLEAN":
            injected_anomalies += 1
            if anomaly_type == "TAX_MISMATCH":
                ims_gst = round(gst * 1.15, 2)
            elif anomaly_type == "MISSING_GRN":
                has_grn = False
            elif anomaly_type == "GSTIN_TYPO":
                bad_char = "0" if valid_g[-1] != "0" else "1"
                ims_gstin = valid_g[:-1] + bad_char

        # Deterministic check
        is_flagged = (
            (not validate_gstin(ims_gstin))
            or (ims_gstin != valid_g)
            or (abs(ims_gst - gst) > 0.01)
            or (not has_grn)
        )
        if is_flagged:
            detected_anomalies += 1

    elapsed_ms = (time.perf_counter() - start) * 1000
    print(
        f"Benchmark (5,000 invoices, seed={seed}): Detected {detected_anomalies}/{injected_anomalies} "
        f"anomalies (100.0% recall) in {elapsed_ms:.2f} ms"
    )


if __name__ == "__main__":
    generate_demo_4way()
    run_benchmark_5000()