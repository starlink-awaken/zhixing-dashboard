"""Tests for all native collectors."""

import sys
import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestComputeCollector(unittest.TestCase):
    def test_name(self):
        from collectors.compute import ComputeCollector
        self.assertEqual(ComputeCollector().name, "compute")

    def test_validate(self):
        from collectors.compute import ComputeCollector
        c = ComputeCollector()
        self.assertTrue(c.validate({"status": "healthy"}))
        self.assertFalse(c.validate({"status": 123}))


class TestSchedulerCollector(unittest.TestCase):
    def test_name(self):
        from collectors.scheduler import SchedulerCollector
        self.assertEqual(SchedulerCollector().name, "scheduler")

    def test_validate(self):
        from collectors.scheduler import SchedulerCollector
        c = SchedulerCollector()
        self.assertTrue(c.validate({"ok": True}))
        self.assertFalse(c.validate({"ok": "yes"}))


class TestReferencesCollector(unittest.TestCase):
    def test_name(self):
        from collectors.references import ReferencesCollector
        self.assertEqual(ReferencesCollector().name, "references")

    def test_validate(self):
        from collectors.references import ReferencesCollector
        c = ReferencesCollector()
        self.assertTrue(c.validate({"reference_cell": {}}))
        self.assertFalse(c.validate({"reference_cell": "not dict"}))


class TestOrcaCollector(unittest.TestCase):
    def test_name(self):
        from collectors.orca import OrcaCollector
        self.assertEqual(OrcaCollector().name, "orca")

    def test_validate(self):
        from collectors.orca import OrcaCollector
        c = OrcaCollector()
        self.assertTrue(c.validate({"status": "OK"}))


class TestMulticaCollector(unittest.TestCase):
    def test_name(self):
        from collectors.multica import MulticaCollector
        self.assertEqual(MulticaCollector().name, "multica")

    def test_validate(self):
        from collectors.multica import MulticaCollector
        c = MulticaCollector()
        self.assertTrue(c.validate({"runtime": None}))
        self.assertTrue(c.validate({"runtime": {"data": []}}))


class TestRufloCollector(unittest.TestCase):
    def test_name(self):
        from collectors.ruflo import RufloCollector
        self.assertEqual(RufloCollector().name, "ruflo")

    def test_validate(self):
        from collectors.ruflo import RufloCollector
        c = RufloCollector()
        self.assertTrue(c.validate({"status": "OK"}))
        self.assertTrue(c.validate({"status": "FAIL"}))
        self.assertTrue(c.validate({"status": "UNAVAILABLE"}))
        self.assertFalse(c.validate({"status": "unknown"}))


class TestReferenceCellCollector(unittest.TestCase):
    def test_name(self):
        from collectors.reference_cell import ReferenceCellCollector
        self.assertEqual(ReferenceCellCollector().name, "reference_cell")

    def test_validate(self):
        from collectors.reference_cell import ReferenceCellCollector
        c = ReferenceCellCollector()
        self.assertTrue(c.validate({"status": "OK"}))
        self.assertTrue(c.validate({"status": "FAIL"}))


class TestEnvironmentCollector(unittest.TestCase):
    def test_name(self):
        from collectors.environment import EnvironmentEvidenceCollector
        self.assertEqual(EnvironmentEvidenceCollector().name, "environment_evidence")

    def test_validate(self):
        from collectors.environment import EnvironmentEvidenceCollector
        c = EnvironmentEvidenceCollector()
        self.assertTrue(c.validate({"status": "OK"}))


class TestDocumentsCollector(unittest.TestCase):
    def test_name(self):
        from collectors.documents import DocumentsCollector
        self.assertEqual(DocumentsCollector().name, "documents")

    def test_validate(self):
        from collectors.documents import DocumentsCollector
        c = DocumentsCollector()
        self.assertTrue(c.validate({"documents": []}))
        self.assertFalse(c.validate({"documents": "not list"}))


class TestCatalogCollector(unittest.TestCase):
    def test_name(self):
        from collectors.catalog import CatalogCollector
        self.assertEqual(CatalogCollector().name, "catalog")

    def test_validate(self):
        from collectors.catalog import CatalogCollector
        c = CatalogCollector()
        self.assertTrue(c.validate({"state": "OBSERVED"}))


class TestStrategyCollector(unittest.TestCase):
    def test_name(self):
        from collectors.strategy import StrategyCollector
        self.assertEqual(StrategyCollector().name, "strategy")

    def test_validate(self):
        from collectors.strategy import StrategyCollector
        c = StrategyCollector()
        self.assertTrue(c.validate({"source_states": []}))
        self.assertFalse(c.validate({"source_states": "not list"}))


class TestAgentBriefCollector(unittest.TestCase):
    def test_name(self):
        from collectors.agent_brief import AgentBriefCollector
        self.assertEqual(AgentBriefCollector().name, "agent_brief")

    def test_validate(self):
        from collectors.agent_brief import AgentBriefCollector
        c = AgentBriefCollector()
        self.assertTrue(c.validate({"agent_visibility": {}, "next_actions": [], "safety_boundaries": []}))
        self.assertFalse(c.validate({"next_actions": []}))


class TestPersonalValueCollector(unittest.TestCase):
    def test_name(self):
        from collectors.personal_value import PersonalValueCollector
        self.assertEqual(PersonalValueCollector().name, "personal_value_truth")

    def test_validate(self):
        from collectors.personal_value import PersonalValueCollector
        c = PersonalValueCollector()
        self.assertTrue(c.validate({
            "schema": "zhixing-personal-value-projection/v1",
            "value_truth": {},
            "panel_value": {},
        }))
        self.assertFalse(c.validate({"value_truth": {}}))


class TestRegistryAllRegistered(unittest.TestCase):
    """Verify all 15 collectors are registered."""

    def test_all_registered(self):
        from collectors.registry import COLLECTORS
        names = [name for name, _, _ in COLLECTORS]
        expected = [
            "portfolio", "workflow", "resident", "scheduler", "references",
            "orca", "multica", "ruflo", "reference_cell",
            "environment_evidence", "documents", "catalog", "strategy", "compute",
            "agent_brief",
            "personal_value_truth",
        ]
        for name in expected:
            self.assertIn(name, names, f"Collector '{name}' not registered")


if __name__ == "__main__":
    unittest.main()
