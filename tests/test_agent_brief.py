import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.agent_brief import AgentBriefCollector
from collectors.base import CollectionError


class TestAgentBriefCollector(unittest.TestCase):

    def test_name(self):
        c = AgentBriefCollector()
        self.assertEqual(c.name, "agent_brief")

    def test_validate_valid(self):
        c = AgentBriefCollector()
        valid = {
            "available": True,
            "agent_visibility": {"gates_passing": 5, "gates_total": 5},
            "next_actions": [{"id": "act-1", "title": "Do task"}],
            "safety_boundaries": ["worktree only"],
        }
        self.assertTrue(c.validate(valid))

    def test_validate_invalid(self):
        c = AgentBriefCollector()
        self.assertFalse(c.validate("not a dict"))
        self.assertFalse(c.validate({"next_actions": []}))  # missing agent_visibility
        self.assertFalse(c.validate({"agent_visibility": {}, "next_actions": "not a list"}))

    @patch("pathlib.Path.is_file")
    def test_collect_missing_file_fallback(self, mock_is_file):
        mock_is_file.return_value = False
        c = AgentBriefCollector()
        data = c.collect()
        self.assertFalse(data["available"])
        self.assertIn("主工作区只读", data["safety_boundaries"][0])
        self.assertEqual(data["next_actions"], [])

    @patch("pathlib.Path.is_file")
    @patch("pathlib.Path.read_text")
    def test_collect_success(self, mock_read, mock_is_file):
        mock_is_file.return_value = True
        mock_read.return_value = json.dumps({
            "health": {"gates_passing": 10, "gates_total": 12},
            "next_actions": [{"id": "step-1", "title": "First action"}],
            "safety_boundaries": ["boundary-1"],
            "generated_at": "2026-09-22T08:00:00Z"
        })
        c = AgentBriefCollector()
        data = c.collect()
        self.assertTrue(data["available"])
        self.assertEqual(data["agent_visibility"]["gates_passing"], 10)
        self.assertEqual(len(data["next_actions"]), 1)
        self.assertEqual(data["safety_boundaries"], ["boundary-1"])

    @patch("pathlib.Path.is_file")
    @patch("pathlib.Path.read_text")
    def test_collect_parse_error(self, mock_read, mock_is_file):
        mock_is_file.return_value = True
        mock_read.return_value = "invalid json {"
        c = AgentBriefCollector()
        with self.assertRaises(CollectionError):
            c.collect()
