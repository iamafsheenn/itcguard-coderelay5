import pandas as pd

books = pd.DataFrame([
    {"inv_no": "INV-101", "gstin": "33AABCU9603R1ZM", "supplier": "Kovai Steel Works", "taxable": 100000, "gst": 18000, "bank_utr": "UTR998811"},
    {"inv_no": "INV-102", "gstin": "33AAACR5055K1Z2", "supplier": "Madras Logistics Pvt Ltd", "taxable": 50000, "gst": 9000, "bank_utr": "UTR998812"},
    {"inv_no": "INV-103", "gstin": "29AABCT1332L1Z5", "supplier": "Apex Industrial Consumables", "taxable": 80000, "gst": 14400, "bank_utr": "UNPAID"},
    {"inv_no": "INV-104", "gstin": "33AAECS4211M1Z9", "supplier": "Sri Balaji Packaging", "taxable": 40000, "gst": 7200, "bank_utr": "UTR998814"},
])

ims = pd.DataFrame([
    {"inv_no": "INV-101", "gstin": "33AABCU9603R1ZM", "supplier": "Kovai Steel Works", "taxable": 100000, "gst": 18000, "status": "PENDING_ACTION"},
    {"inv_no": "INV-102", "gstin": "33AAACR5055K1Z2", "supplier": "Madras Logistics Pvt Ltd", "taxable": 66667, "gst": 12000, "status": "PENDING_ACTION"},
    {"inv_no": "INV-103", "gstin": "29AABCT1332L1Z5", "supplier": "Apex Industrial Consumables", "taxable": 80000, "gst": 14400, "status": "PENDING_ACTION"},
    {"inv_no": "INV-104", "gstin": "33AAECS4211M1Z8", "supplier": "Sri Balaji Packaging", "taxable": 40000, "gst": 7200, "status": "PENDING_ACTION"},
])

grn = pd.DataFrame([
    {"inv_no": "INV-101", "grn_id": "GRN-501", "received_qty_ok": True},
    {"inv_no": "INV-102", "grn_id": "GRN-502", "received_qty_ok": True},
    {"inv_no": "INV-104", "grn_id": "GRN-504", "received_qty_ok": True},
])

books.to_csv("data/purchase_books.csv", index=False)
ims.to_csv("data/ims_portal_inbox.csv", index=False)
grn.to_csv("data/warehouse_grn.csv", index=False)
print("Synthetic datasets generated successfully!")
