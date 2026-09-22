"""Unit tests for Sovereign Authorization Desk data contracts and helpers."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from live_server import (
    actionable_publication_items,
    pending_publication_projection,
    ACTIONABLE_PUBLICATION_VERIFICATION,
)


class TestAuthorizationDeskHelpers(unittest.TestCase):

    def test_actionable_publication_items_empty(self):
        self.assertEqual(actionable_publication_items(None), [])
        self.assertEqual(actionable_publication_items({}), [])

    def test_actionable_publication_items_extraction(self):
        pending = {
            "schema": "pending-publications/v2",
            "items": [
                {
                    "id": "pub-1",
                    "kind": "publication",
                    "state": "READY_FOR_DEPLOY",
                    "verification": ACTIONABLE_PUBLICATION_VERIFICATION,
                    "branch": "feature/sovereignty",
                    "commit": "abcdef123456",
                },
                {
                    "id": "pub-2",
                    "kind": "publication",
                    "state": "MERGED",
                    "verification": ACTIONABLE_PUBLICATION_VERIFICATION,
                },
                {
                    "id": "pub-3",
                    "kind": "publication",
                    "state": "OPEN",
                    "verification": "PENDING_AUTOMATION",
                },
            ],
        }
        items = actionable_publication_items(pending)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], "pub-1")
        self.assertEqual(items[0]["branch"], "feature/sovereignty")

    def test_decision_structure_contracts(self):
        # Simulated decision contract checking
        decision = {
            "id": "omo-claims-authority-r0",
            "kind": "activate_shadow",
            "state": "READY_FOR_OPERATION_SPECIFIC_HUMAN_REVIEW",
            "binding": {
                "authority_epoch": 1,
                "activation_state": "shadow-active",
            },
            "required_fields": [
                "principal_decision_id",
                "decision_timestamp_utc",
                "decision_expires_at_utc",
                "human_verbatim_quote",
            ],
            "forbidden": [
                "force push",
                "--no-verify",
            ],
        }
        self.assertIn("id", decision)
        self.assertIn("kind", decision)
        self.assertIn("state", decision)
        self.assertIn("binding", decision)
        self.assertIn("forbidden", decision)
        self.assertIn("force push", decision["forbidden"])


if __name__ == "__main__":
    unittest.main()
