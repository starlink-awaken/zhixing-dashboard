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


if __name__ == "__main__":
    unittest.main()
