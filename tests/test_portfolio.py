"""Tests for the portfolio collector."""

import sys
import os
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.portfolio import PortfolioCollector
from collectors.base import CollectionError


class TestPortfolioCollector(unittest.TestCase):
    """Test the PortfolioCollector."""

    def test_name(self):
        """Collector has correct name."""
        c = PortfolioCollector()
        self.assertEqual(c.name, "portfolio")

    def test_validate_valid_data(self):
        """validate() returns True for valid data."""
        c = PortfolioCollector()
        data = {
            "actual": 2,
            "bet_records": [{"id": "a"}, {"id": "b"}],
            "counts": {"done": 1, "in_progress": 1},
        }
        self.assertTrue(c.validate(data))

    def test_validate_missing_actual(self):
        """validate() returns False when actual is missing."""
        c = PortfolioCollector()
        data = {"bet_records": []}
        self.assertFalse(c.validate(data))

    def test_validate_mismatch_count(self):
        """validate() returns False when actual != len(bet_records)."""
        c = PortfolioCollector()
        data = {"actual": 5, "bet_records": [{"id": "a"}]}
        self.assertFalse(c.validate(data))

    def test_validate_not_list(self):
        """validate() returns False when bet_records is not a list."""
        c = PortfolioCollector()
        data = {"actual": 1, "bet_records": "not a list"}
        self.assertFalse(c.validate(data))

    @patch.dict(os.environ, {}, clear=True)
    @patch("collectors.portfolio._read_cmd", side_effect=RuntimeError("GitHub API unavailable"))
    def test_remote_failure_without_trusted_binding_never_reads_working_ledger(self, command):
        """A reachable working file cannot manufacture a fixed-main identity."""
        with patch("pathlib.Path.read_text", side_effect=AssertionError("working file read")):
            with self.assertRaises(CollectionError) as error:
                PortfolioCollector().collect()
        self.assertIn("bound_configuration", error.exception.reason)
        self.assertIn("remote_main_oid", error.exception.reason)

    def test_project_bet(self):
        """_project_bet extracts core fields."""
        bet = {"id": "test-1", "title": "My BET", "status": "in_progress", "extra": "ignored"}
        result = PortfolioCollector._project_bet(bet)
        self.assertEqual(result["id"], "test-1")
        self.assertEqual(result["title"], "My BET")
        self.assertEqual(result["status"], "in_progress")
        self.assertNotIn("extra", result)

    def test_project_bet_not_dict(self):
        """_project_bet returns empty dict for non-dict input."""
        result = PortfolioCollector._project_bet("not a dict")
        self.assertEqual(result, {})

    def test_project_vision(self):
        """_project_vision extracts vision fields."""
        vision = {"id": "v1", "owner": "test", "extra": "ignored"}
        result = PortfolioCollector._project_vision(vision)
        self.assertEqual(result["id"], "v1")
        self.assertEqual(result["owner"], "test")
        self.assertNotIn("extra", result)

    def test_project_vision_not_dict(self):
        """_project_vision returns empty dict for non-dict."""
        result = PortfolioCollector._project_vision(None)
        self.assertEqual(result, {})

    def test_is_complete(self):
        """_is_complete checks portfolio_binding."""
        bet_complete = {"portfolio_binding": {"campaign_ref": "c1", "objective_refs": ["o1"]}}
        bet_incomplete = {"portfolio_binding": {"campaign_ref": "c1"}}
        self.assertTrue(PortfolioCollector._is_complete(bet_complete))
        self.assertFalse(PortfolioCollector._is_complete(bet_incomplete))


if __name__ == "__main__":
    unittest.main()
