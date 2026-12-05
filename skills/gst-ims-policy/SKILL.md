---
name: gst-ims-policy
description: Pre-filing GST Invoice Management System (IMS) 4-way reconciliation and supplier default firewall rules.
---

# GST IMS & Input Tax Credit Protection Policy

1. **4-Way Verification Mandate:** Never recommend `ACCEPT` on an IMS invoice unless all four match: Purchase Register, IMS Inbox, Warehouse GRN (`received_qty_ok == True`), and valid GSTIN.
2. **Missing GRN Rule:** If an invoice appears in IMS without a matching Warehouse GRN, classify as `KEEP_PENDING` to prevent deemed auto-acceptance before physical delivery.
3. **Tax Amount Mismatch:** If IMS GST exceeds Purchase Register GST, classify as `KEEP_PENDING` and draft a bilingual (English + Tamil/Hindi) supplier debit-note/amendment request.
4. **GSTIN Typo / Low Confidence:** Isolate any row with a 1-character GSTIN mismatch into `MANUAL_CA_REVIEW` rather than auto-rejecting.
5. **Bhandari Scrap & Shaurya Alloys Protection:** If a supplier is flagged in Memory as a repeat late-filer, recommend holding the GST portion of vendor payout and assemble the 3-part genuineness bundle (Invoice + GRN + Bank UTR).
6. **Mandatory Human Gate:** Always pause for explicit human approval before calling `submit_ims_decisions` or `send_supplier_notice`.
