"""Unit tests for ProposalStore."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from proposals_store import ProposalStore, PROPOSAL_TYPES


class TestProposalStore(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp(prefix="test_prop_"))
        self.store = ProposalStore(storage_dir=self.test_dir)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_submit_and_get_proposal(self):
        doc = self.store.submit(
            agent_id="test-agent-01",
            proposal_type="scene_card_promotion",
            title="场景卡升级至 supervised",
            description="达成 30 个校准样本，申请升级",
            payload={"scene_id": "inbox-to-decision", "target_level": "supervised"}
        )
        self.assertTrue(doc["id"].startswith("prop-"))
        self.assertEqual(doc["status"], "pending")
        self.assertEqual(doc["proposal_type"], "scene_card_promotion")

        fetched = self.store.get_proposal(doc["id"])
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["title"], "场景卡升级至 supervised")
        self.assertEqual(fetched["payload"]["target_level"], "supervised")

    def test_list_proposals(self):
        p1 = self.store.submit("a1", "bet_unblock", "BET修复", "desc1")
        p2 = self.store.submit("a2", "drift_patch", "漂移修复", "desc2")
        all_props = self.store.list_proposals()
        self.assertEqual(len(all_props), 2)

        self.store.adjudicate(p1["id"], "approved", "通过批准")
        pending = self.store.list_proposals(status="pending")
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["id"], p2["id"])

    def test_adjudicate_proposal(self):
        p = self.store.submit("a1", "general", "主权提议", "desc")
        res = self.store.adjudicate(p["id"], "approved", "Principal已批准执行")
        self.assertEqual(res["status"], "approved")
        self.assertEqual(res["adjudicator"], "Principal")
        self.assertEqual(res["reviewer_note"], "Principal已批准执行")
        self.assertIsNotNone(res["adjudicated_at"])

    def test_adjudicate_invalid_verdict(self):
        p = self.store.submit("a1", "general", "测试", "desc")
        with self.assertRaises(ValueError):
            self.store.adjudicate(p["id"], "unknown_verdict")


if __name__ == "__main__":
    unittest.main()
