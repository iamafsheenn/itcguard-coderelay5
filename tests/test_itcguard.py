import json
import unittest
import mcp_server.gst_ims_mcp as m


class TestITCGuard(unittest.TestCase):
    def setUp(self):
        m.reset_demo_state()

    def test_503_recovery_and_snapshot_warning(self):
        first = json.loads(m.fetch_reconciliation_data())
        self.assertEqual(first["http_status"], 503)
        self.assertIn("STALE_DATA_WARNING", first["warning"])

        second = json.loads(m.fetch_reconciliation_data())
        self.assertEqual(second["http_status"], 200)

    def test_deterministic_4way_math_and_checksum(self):
        res = json.loads(m.reconcile_4way())
        self.assertEqual(res["summary_metrics"]["itc_protected_accept_inr"], 18000.0)
        by_id = {r["invoice_id"]: r for r in res["invoice_results"]}
        self.assertEqual(by_id["INV-101"]["recommended_decision"], "ACCEPT")
        self.assertEqual(by_id["INV-102"]["recommended_decision"], "KEEP_PENDING")
        self.assertTrue(by_id["INV-102"]["memory_repeat_offender"])
        self.assertEqual(by_id["INV-103"]["recommended_decision"], "KEEP_PENDING")
        self.assertEqual(by_id["INV-104"]["recommended_decision"], "MANUAL_CA_REVIEW")
        self.assertFalse(by_id["INV-104"]["ims_gstin_checksum_valid"])

    def test_policy_blocks_accept_without_grn(self):
        bad_payload = json.dumps([
            {"invoice_id": "INV-103", "decision": "ACCEPT", "reason": "Force accept without GRN"}
        ])
        staged = json.loads(m.stage_ims_decisions(bad_payload))
        self.assertEqual(staged["status"], "POLICY_VIOLATION_BLOCKED")

    def test_two_phase_approval_gate(self):
        valid_payload = json.dumps([
            {"invoice_id": "INV-101", "decision": "ACCEPT", "reason": "Clean 4-way match"}
        ])
        staged = json.loads(m.stage_ims_decisions(valid_payload))
        sid = staged["staging_id"]

        blocked = json.loads(m.commit_ims_decisions(sid, approved=False))
        self.assertEqual(blocked["status"], "COMMIT_BLOCKED_NO_APPROVAL")

        committed = json.loads(m.commit_ims_decisions(sid, approved=True))
        self.assertEqual(committed["status"], "COMMITTED_TO_IMS_AND_MEMORY")


if __name__ == "__main__":
    unittest.main()