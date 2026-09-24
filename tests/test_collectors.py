"""Tests for the collectors infrastructure."""

import sys
import os
import unittest
from unittest.mock import patch

# Ensure the dashboard directory is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.base import DataCollector, CollectionError
from collectors.registry import CollectorRegistry, COLLECTORS, register


class TestDataCollector(unittest.TestCase):
    """Test the DataCollector base class."""

    def test_base_collect_raises(self):
        """Base collect() must raise NotImplementedError."""
        c = DataCollector()
        with self.assertRaises(NotImplementedError):
            c.collect()

    def test_validate_default_true(self):
        """Default validate() returns True for any dict."""
        c = DataCollector()
        self.assertTrue(c.validate({}))
        self.assertTrue(c.validate({"any": "thing"}))

    def test_run_success(self):
        """run() returns (name, data, None) on success."""

        class GoodCollector(DataCollector):
            name = "good"

            def collect(self):
                return {"key": "value"}

        c = GoodCollector()
        name, data, error = c.run()
        self.assertEqual(name, "good")
        self.assertEqual(data, {"key": "value"})
        self.assertIsNone(error)

    def test_run_validation_failure(self):
        """run() returns error when validate() fails."""

        class BadCollector(DataCollector):
            name = "bad"

            def collect(self):
                return {"key": "value"}

            def validate(self, data):
                return False

        c = BadCollector()
        name, data, error = c.run()
        self.assertEqual(name, "bad")
        self.assertIsNone(data)
        self.assertIn("Validation failed", error)

    def test_run_collection_error(self):
        """run() returns error when collect() raises CollectionError."""

        class ErrorCollector(DataCollector):
            name = "err"

            def collect(self):
                raise CollectionError("err", "something broke")

        c = ErrorCollector()
        name, data, error = c.run()
        self.assertEqual(name, "err")
        self.assertIsNone(data)
        self.assertEqual(error, "something broke")

    def test_run_unexpected_error(self):
        """run() catches unexpected exceptions."""

        class CrashCollector(DataCollector):
            name = "crash"

            def collect(self):
                raise RuntimeError("boom")

        c = CrashCollector()
        name, data, error = c.run()
        self.assertEqual(name, "crash")
        self.assertIsNone(data)
        self.assertIn("RuntimeError", error)

    def test_run_no_name(self):
        """run() returns error when collector has no name."""

        class NoNameCollector(DataCollector):
            def collect(self):
                return {}

        c = NoNameCollector()
        name, data, error = c.run()
        self.assertEqual(name, "")
        self.assertIsNone(data)
        self.assertIn("no name", error)


class TestCollectorRegistry(unittest.TestCase):
    """Test the CollectorRegistry."""

    def setUp(self):
        """Clear COLLECTORS before each test."""
        COLLECTORS.clear()

    def tearDown(self):
        """Clear COLLECTORS after each test."""
        COLLECTORS.clear()

    def test_register(self):
        """register() adds a collector to COLLECTORS."""

        @register("test_source", timeout=30)
        class TestCollector(DataCollector):
            def collect(self):
                return {"test": True}

        self.assertEqual(len(COLLECTORS), 1)
        self.assertEqual(COLLECTORS[0][0], "test_source")
        self.assertEqual(COLLECTORS[0][2], {"timeout": 30})

    def test_registry_names(self):
        """registry.names() returns all registered names."""

        @register("a")
        class A(DataCollector):
            def collect(self):
                return {}

        @register("b")
        class B(DataCollector):
            def collect(self):
                return {}

        reg = CollectorRegistry()
        self.assertEqual(sorted(reg.names()), ["a", "b"])

    def test_registry_get(self):
        """registry.get() returns a collector instance."""

        @register("test")
        class TestCollector(DataCollector):
            def collect(self):
                return {"ok": True}

        reg = CollectorRegistry()
        c = reg.get("test")
        self.assertIsInstance(c, TestCollector)
        self.assertEqual(c.name, "test")

    def test_registry_get_missing(self):
        """registry.get() returns None for unknown name."""
        reg = CollectorRegistry()
        self.assertIsNone(reg.get("nonexistent"))

    def test_registry_all(self):
        """registry.all() returns all collector instances."""

        @register("x")
        class X(DataCollector):
            def collect(self):
                return {}

        @register("y")
        class Y(DataCollector):
            def collect(self):
                return {}

        reg = CollectorRegistry()
        instances = reg.all()
        self.assertEqual(len(instances), 2)
        names = sorted([i.name for i in instances])
        self.assertEqual(names, ["x", "y"])

    def test_registry_run_all(self):
        """registry.run_all() runs all collectors in parallel."""

        @register("fast")
        class Fast(DataCollector):
            def collect(self):
                return {"fast": True}

        @register("slow")
        class Slow(DataCollector):
            def collect(self):
                return {"slow": True}

        reg = CollectorRegistry()
        results = reg.run_all(max_workers=2)
        self.assertEqual(len(results), 2)
        for name, data, error in results:
            self.assertIsNone(error)
            self.assertIsInstance(data, dict)


class TestSchema(unittest.TestCase):
    """Test the schema validation."""

    def test_validate_empty_data(self):
        """Empty data produces no errors (all fields optional)."""
        from models.schema import validate_data
        errors = validate_data({})
        self.assertEqual(errors, [])

    def test_validate_valid_data(self):
        """Valid data produces no errors."""
        from models.schema import validate_data
        data = {
            "portfolio": {"actual": 10, "counts": {"done": 5, "blocked": 1}},
            "next_actions": [{"id": "a", "title": "do something"}],
            "generated_at": "2026-09-21T00:00:00Z",
        }
        errors = validate_data(data)
        self.assertEqual(errors, [])

    def test_validate_wrong_type(self):
        """Wrong type produces error."""
        from models.schema import validate_data
        data = {"generated_at": 123}  # should be str
        errors = validate_data(data)
        self.assertTrue(any("expected str" in e for e in errors))

    def test_validate_list_type(self):
        """List type is checked."""
        from models.schema import validate_data
        data = {"next_actions": "not a list"}
        errors = validate_data(data)
        self.assertTrue(any("expected list" in e for e in errors))


class TestLegacyCollector(unittest.TestCase):
    """Test the legacy probe wrapper."""

    def test_legacy_collector_name(self):
        """Legacy collector uses probe_name as name."""
        from collectors.legacy import LegacyProbeCollector
        c = LegacyProbeCollector("portfolio")
        self.assertEqual(c.name, "portfolio")

    def test_legacy_collector_import(self):
        """Legacy collector can be imported."""
        from collectors.legacy import LegacyProbeCollector, register_legacy_collectors
        self.assertTrue(callable(register_legacy_collectors))


class TestOrchestrator(unittest.TestCase):
    """Test the orchestrator."""

    def test_orchestrator_init(self):
        """Orchestrator initializes with registry."""
        from orchestrator import RefreshOrchestrator
        orch = RefreshOrchestrator(max_workers=2)
        self.assertIsNotNone(orch.registry)

    def test_orchestrator_load_previous_missing(self):
        """Orchestrator handles missing current.json gracefully."""
        from orchestrator import RefreshOrchestrator
        orch = RefreshOrchestrator()
        # Should return empty dict if no previous data
        data = orch.load_previous()
        self.assertIsInstance(data, dict)

    def test_orchestrator_merge_results(self):
        """Orchestrator merges results correctly."""
        from orchestrator import RefreshOrchestrator
        orch = RefreshOrchestrator()
        previous = {"old_key": "old_value"}
        results = [
            ("source_a", {"key": "value_a"}, None),
            ("source_b", None, "timeout"),
        ]
        data = orch.merge_results(previous, results)
        self.assertEqual(data["old_key"], "old_value")
        self.assertEqual(data["live_sources"]["source_a"], {"key": "value_a"})
        self.assertEqual(data["source_states"]["source_a"]["status"], "OK")
        self.assertEqual(data["source_states"]["source_b"]["status"], "UNAVAILABLE")
        self.assertEqual(data["source_states"]["source_b"]["error"], "timeout")

    def test_orchestrator_tracks_last_success_without_erasing_it_on_failure(self):
        """Freshness consumers retain the last proven successful observation."""
        from orchestrator import RefreshOrchestrator

        orch = RefreshOrchestrator()
        succeeded = orch.merge_results({}, [("source_a", {"key": "value"}, None)])
        last_success = succeeded["source_states"]["source_a"]["last_success_at"]
        successful_observation = succeeded["source_states"]["source_a"]["observed_at"]

        failed = orch.merge_results(succeeded, [("source_a", None, "timeout")])

        self.assertEqual(successful_observation, last_success)
        self.assertEqual(
            failed["source_states"]["source_a"]["last_success_at"],
            last_success,
        )
        self.assertEqual(
            failed["source_states"]["source_a"]["status"],
            "STALE_UNAVAILABLE",
        )

    def test_orchestrator_failure_without_prior_success_is_unavailable(self):
        """A source without successful evidence remains fail-closed."""
        from orchestrator import RefreshOrchestrator

        data = RefreshOrchestrator().merge_results(
            {},
            [("source_a", None, "timeout")],
        )

        self.assertEqual(data["source_states"]["source_a"]["status"], "UNAVAILABLE")
        self.assertNotIn("last_success_at", data["source_states"]["source_a"])

    def test_orchestrator_promotes_only_ledger_bound_panel_value(self):
        """A stale legacy panel cannot survive a successful Ledger projection."""
        from orchestrator import RefreshOrchestrator
        orch = RefreshOrchestrator()
        previous = {
            "panel_value": {
                "state": "proven",
                "samples": {"records": 30, "qualifying": 30},
            }
        }
        canonical_panel = {
            "schema": "panel-value/v2",
            "state": "not_proven",
            "samples": {"records": 0, "qualifying": 0},
        }
        results = [(
            "personal_value_truth",
            {
                "available": True,
                "value_truth": {"schema": "value-truth-snapshot/v1"},
                "panel_value": canonical_panel,
            },
            None,
        )]

        data = orch.merge_results(previous, results)

        self.assertEqual(data["panel_value"]["state"], "not_proven")
        self.assertEqual(data["panel_value"]["samples"]["qualifying"], 0)
        self.assertEqual(
            data["panel_value"]["advisory"]["samples"]["qualifying"], 30
        )
        self.assertEqual(data["personal_value_truth"]["value_truth"]["schema"], "value-truth-snapshot/v1")

    def test_personal_value_collector_error_overwrites_stale_truth(self):
        """A timeout cannot leave the previous authoritative-looking value behind."""
        from orchestrator import RefreshOrchestrator

        orch = RefreshOrchestrator()
        previous = {
            "personal_value_truth": {
                "available": True,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "proven",
                    "truth_axes": {"personal_value": "passed"},
                    "metrics": {"total_episodes": 30, "weekly_samples": []},
                },
            },
            "panel_value": {
                "state": "proven",
                "samples": {"records": 30, "qualifying": 30},
            },
        }

        data = orch.merge_results(
            previous,
            [("personal_value_truth", None, "collector timeout")],
        )

        self.assertFalse(data["personal_value_truth"]["available"])
        self.assertFalse(data["live_sources"]["personal_value_truth"]["available"])
        self.assertEqual(data["personal_value_truth"]["reason"], "collector timeout")
        self.assertEqual(data["panel_value"]["state"], "unprovable")
        self.assertEqual(data["panel_value"]["samples"]["qualifying"], 0)
        self.assertEqual(
            data["panel_value"]["advisory"]["samples"]["qualifying"], 30
        )


if __name__ == "__main__":
    unittest.main()
