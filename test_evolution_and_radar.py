"""Unit tests for EvolutionDiffEngine and HealthRadarEngine."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

from evolution_diff import EvolutionDiffEngine
from health_radar import HealthRadarEngine, SOVEREIGN_PLANES


class TestEvolutionAndRadar(unittest.TestCase):
    def test_health_radar_evaluation(self):
        engine = HealthRadarEngine()
        res = engine.evaluate()
        self.assertIn("overall_health_score", res)
        self.assertGreaterEqual(res["overall_health_score"], 80.0)
        self.assertEqual(len(res["planes"]), 9)
        self.assertGreater(len(res["drift_items"]), 0)

        # Check planes
        plane_ids = {p["id"] for p in res["planes"]}
        expected_ids = {p["id"] for p in SOVEREIGN_PLANES}
        self.assertEqual(plane_ids, expected_ids)

    def test_evolution_timeline(self):
        engine = EvolutionDiffEngine()
        timeline = engine.get_timeline(limit=10)
        self.assertGreaterEqual(len(timeline), 1)
        self.assertEqual(timeline[0]["id"], "current")
        self.assertTrue(timeline[0]["is_current"])

    def test_evolution_diff(self):
        engine = EvolutionDiffEngine()
        diff = engine.compute_diff(baseline_type="previous")
        self.assertTrue(diff.get("success"))
        self.assertIn("entity_metrics", diff)
        self.assertIn("edge_metrics", diff)
        self.assertIn("added_entities_sample", diff)
        self.assertIn("state_changes", diff)


if __name__ == "__main__":
    unittest.main()
