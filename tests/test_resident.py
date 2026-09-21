"""Tests for the resident collector."""

import json
import sys
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.resident import ResidentCollector


class TestResidentCollector(unittest.TestCase):

    def test_name(self):
        c = ResidentCollector()
        self.assertEqual(c.name, "resident")

    def test_validate_valid(self):
        c = ResidentCollector()
        self.assertTrue(c.validate({"sentinels": {}, "total": 0}))

    def test_validate_missing_sentinels(self):
        c = ResidentCollector()
        self.assertFalse(c.validate({"total": 0}))

    def test_collect_no_dir(self):
        c = ResidentCollector()
        with patch("pathlib.Path.is_dir", return_value=False):
            data = c.collect()
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["healthy"], 0)

    def test_collect_with_sentinels(self):
        c = ResidentCollector()
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create sentinels in the expected path
            sentinels_dir = Path(tmpdir) / ".omo" / "_delivery" / "resident-orchestrator" / "watermarks"
            sentinels_dir.mkdir(parents=True)

            # Create test sentinel files
            (sentinels_dir / "resident-agent1.json").write_text(json.dumps({
                "status": "active", "last_tick": "2026-09-21T00:00:00Z", "healthy": True
            }))
            (sentinels_dir / "resident-agent2.json").write_text(json.dumps({
                "status": "down", "last_tick": "2026-09-20T00:00:00Z", "healthy": False
            }))

            with patch("collectors.resident.WORKSPACE", Path(tmpdir)):
                data = c.collect()

        self.assertEqual(data["total"], 2)
        self.assertEqual(data["healthy"], 1)
        self.assertEqual(data["unhealthy"], 1)


if __name__ == "__main__":
    unittest.main()
