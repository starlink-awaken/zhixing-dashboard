"""Tests for the workflow collector."""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.workflow import WorkflowCollector
from collectors.base import CollectionError


class TestWorkflowCollector(unittest.TestCase):

    def test_name(self):
        c = WorkflowCollector()
        self.assertEqual(c.name, "workflow")

    def test_validate_valid(self):
        c = WorkflowCollector()
        self.assertTrue(c.validate({"run_count": 5, "lock_count": 0, "findings": []}))

    def test_validate_missing_run_count(self):
        c = WorkflowCollector()
        self.assertFalse(c.validate({"lock_count": 0, "findings": []}))

    def test_validate_missing_findings(self):
        c = WorkflowCollector()
        self.assertFalse(c.validate({"run_count": 5, "lock_count": 0}))

    @patch("collectors.workflow._run_cmd")
    def test_collect_success(self, mock_cmd):
        mock_cmd.return_value = '{"ok": true, "decision": "continue", "run_count": 3, "lock_count": 0, "findings": []}'
        c = WorkflowCollector()
        with patch("pathlib.Path.is_dir", return_value=False):
            data = c.collect()
        self.assertEqual(data["run_count"], 3)
        self.assertEqual(data["lock_count"], 0)

    @patch("collectors.workflow._run_cmd")
    def test_collect_not_ok(self, mock_cmd):
        mock_cmd.return_value = '{"ok": false}'
        c = WorkflowCollector()
        with self.assertRaises(CollectionError):
            c.collect()

    @patch("collectors.workflow._run_cmd")
    def test_collect_bad_json(self, mock_cmd):
        mock_cmd.return_value = "not json"
        c = WorkflowCollector()
        with self.assertRaises(CollectionError):
            c.collect()

    @patch("collectors.workflow._run_cmd")
    def test_collect_schema_changed(self, mock_cmd):
        mock_cmd.return_value = '{"ok": true, "run_count": "not_int"}'
        c = WorkflowCollector()
        with self.assertRaises(CollectionError):
            c.collect()


if __name__ == "__main__":
    unittest.main()
