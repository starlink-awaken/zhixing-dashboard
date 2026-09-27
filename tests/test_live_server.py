"""Unit tests for live_server helper functions and projection logic."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from live_server import (
    safe_identifier,
    safe_timestamp,
    pending_publication_projection,
    ACTIONABLE_PUBLICATION_VERIFICATION,
    value_proof_readiness_payload,
)


class TestLiveServerSecurityAndHelpers(unittest.TestCase):

    def test_safe_identifier_valid(self):
        self.assertEqual(safe_identifier("workflow_1"), "workflow_1")
        self.assertEqual(safe_identifier("workflow-123.abc:v1"), "workflow-123.abc:v1")
        self.assertEqual(safe_identifier(42), "42")

    def test_safe_identifier_invalid_types_or_chars(self):
        self.assertIsNone(safe_identifier(None))
        self.assertIsNone(safe_identifier(True))
        self.assertIsNone(safe_identifier("../traversal"))
        self.assertIsNone(safe_identifier("id with spaces"))
        self.assertIsNone(safe_identifier("!invalid"))

    def test_safe_identifier_rejects_sensitive_tokens(self):
        self.assertIsNone(safe_identifier("ghp_1234567890abcdef"))
        self.assertIsNone(safe_identifier("bearer_token"))
        self.assertIsNone(safe_identifier("api_key_value"))
        self.assertIsNone(safe_identifier("password123"))

    def test_safe_timestamp_iso(self):
        record = {"timestamp": "2026-09-22T08:00:00Z"}
        ts = safe_timestamp(record)
        self.assertIsNotNone(ts)
        self.assertTrue(ts.startswith("2026-09-22T08:00:00"))

    def test_safe_timestamp_numeric(self):
        record = {"ts": 1790000000}
        ts = safe_timestamp(record)
        self.assertIsNotNone(ts)

    def test_safe_timestamp_invalid(self):
        self.assertIsNone(safe_timestamp({}))
        self.assertIsNone(safe_timestamp({"timestamp": "not-a-date"}))
        self.assertIsNone(safe_timestamp({"timestamp": True}))


class TestPendingPublicationProjection(unittest.TestCase):

    def test_empty_or_none(self):
        res = pending_publication_projection(None)
        self.assertFalse(res["available"])
        self.assertEqual(res["items"], [])

    def test_actionable_filtering(self):
        pending = {
            "schema": "test/v1",
            "items": [
                {
                    "id": "item-1",
                    "state": "READY",
                    "verification": ACTIONABLE_PUBLICATION_VERIFICATION,
                },
                {
                    "id": "item-2",
                    "state": "MERGED",
                    "verification": ACTIONABLE_PUBLICATION_VERIFICATION,
                },
                {
                    "id": "item-3",
                    "state": "OPEN",
                    "verification": "UNVERIFIED",
                },
            ],
        }
        res = pending_publication_projection(pending)
        self.assertTrue(res["available"])
        self.assertEqual(len(res["items"]), 1)
        self.assertEqual(res["items"][0]["id"], "item-1")
        self.assertEqual(res["terminal_items_count"], 1)
        self.assertEqual(res["invalid_items_count"], 1)


class TestLedgerBoundValueReadiness(unittest.TestCase):
    def test_legacy_thirty_of_thirty_is_advisory_only(self):
        snapshot = {
            "panel_value": {
                "state": "not_proven",
                "samples": {
                    "records": 30,
                    "qualifying": 30,
                    "accepted": 30,
                    "net_saved_seconds": 9999,
                },
                "advisory": {"samples": {"records": 30, "qualifying": 30}},
            },
            "personal_value_truth": {
                "available": True,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                    "truth_axes": {"personal_value": "not_ready"},
                    "metrics": {
                        "total_episodes": 0,
                        "weekly_samples": [],
                        "gate_gaps": ["no_episodes_observed"],
                    },
                },
            },
            "value_evidence_validation": {"qualifying": 30, "v2_records": 30},
        }

        payload = value_proof_readiness_payload(snapshot)

        self.assertEqual(payload["schema_version"], "agent-value-proof-readiness/v3")
        self.assertEqual(payload["state"], "NOT_PROVEN")
        self.assertEqual(payload["samples"]["qualifying"], 0)
        self.assertEqual(payload["samples"]["accepted"], 0)
        self.assertEqual(payload["samples"]["net_saved_seconds"], 0)
        self.assertEqual(payload["samples"]["remaining"], 30)
        self.assertEqual(payload["advisory"]["validation"]["qualifying"], 30)

    def test_missing_ledger_truth_fails_closed(self):
        payload = value_proof_readiness_payload({
            "panel_value": {"state": "proven", "samples": {"qualifying": 30}}
        })

        self.assertEqual(payload["state"], "UNPROVABLE")
        self.assertEqual(payload["samples"]["qualifying"], 0)
        self.assertIn("ledger_value_truth_unavailable", payload["state_reason"])


if __name__ == "__main__":
    unittest.main()
