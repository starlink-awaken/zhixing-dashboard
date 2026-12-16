"""Test suite for new evolution endpoints: copilot, proposals, health radar, evolution diff."""
from __future__ import annotations

import json
import unittest
import urllib.error
import urllib.request

SERVER_BASE = "http://127.0.0.1:43191/api/v1"


class TestNewEvolutionEndpoints(unittest.TestCase):
    def _get(self, path: str):
        url = f"{SERVER_BASE}/{path}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, payload: dict):
        url = f"{SERVER_BASE}/{path}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def test_copilot_presets(self):
        res = self._get("copilot/presets")
        data = res.get("data", {})
        self.assertIn("presets", data)
        self.assertGreaterEqual(len(data["presets"]), 4)

    def test_health_radar(self):
        res = self._get("health/radar")
        data = res.get("data", {})
        self.assertIn("overall_health_score", data)
        self.assertEqual(len(data["planes"]), 9)
        self.assertIn("drift_items", data)

    def test_evolution_timeline(self):
        res = self._get("evolution/timeline")
        data = res.get("data", {})
        self.assertIn("timeline", data)
        self.assertGreaterEqual(len(data["timeline"]), 1)

    def test_evolution_diff(self):
        res = self._get("evolution/diff")
        data = res.get("data", {})
        self.assertTrue(data.get("success"))
        self.assertIn("entity_metrics", data)
        self.assertIn("edge_metrics", data)

    def test_proposals_lifecycle(self):
        # 1. Submit
        submit_res = self._post("proposals/submit", {
            "agent_id": "test-sentinel",
            "proposal_type": "bet_unblock",
            "title": "测试自动化提交提案",
            "description": "说明原因",
            "payload": {"bet_id": "BET-Y1Q4-T7-03"}
        })
        self.assertEqual(submit_res.get("authorization_mode"), "single-user-loopback")
        prop = submit_res.get("data", {})
        self.assertEqual(prop.get("status"), "pending")
        prop_id = prop["id"]

        # 2. List
        list_res = self._get("proposals/list")
        props = list_res.get("data", {}).get("proposals", [])
        self.assertTrue(any(p["id"] == prop_id for p in props))

        # 3. Adjudicate
        adj_res = self._post("proposals/adjudicate", {
            "id": prop_id,
            "verdict": "approved",
            "reviewer_note": "测试主权裁决",
            "adjudicator": "Principal"
        })
        self.assertEqual(adj_res.get("data", {}).get("status"), "approved")
        self.assertEqual(adj_res.get("data", {}).get("adjudicator"), "Principal")


if __name__ == "__main__":
    unittest.main()
