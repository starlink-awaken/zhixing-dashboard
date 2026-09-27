"""Ledger-bound personal value projection tests."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.personal_value import (  # noqa: E402
    PersonalValueCollector,
    project_panel_value,
)


def _truth(*, status: str = "not_ready", total: int = 0, qualifying: int = 0) -> dict:
    weeks = []
    if total or qualifying:
        weeks = [
            {
                "week_key": "2026-W39",
                "total_episodes": total,
                "qualifying_episodes": qualifying,
                "system_accept_episodes": qualifying,
                "summed_review_seconds": 30.0 * qualifying,
                "summed_saved_seconds": 90.0 * qualifying,
                "gate_met": qualifying >= 3,
            }
        ]
    return {
        "schema": "value-truth-snapshot/v1",
        "status": status,
        "observed_at": "2026-09-23T19:00:00Z",
        "truth_axes": {
            "engineering_delivery": "not_measured",
            "operational_proof": "proven",
            "personal_value": "passed" if status == "proven" else status,
        },
        "metrics": {
            "total_episodes": total,
            "weekly_samples": weeks,
            "verdict_distribution": {"accept": qualifying},
            "gate_gaps": [] if status == "proven" else ["no_episodes_observed"],
        },
        "source": {
            "kind": "omo_causal_event_ledger",
            "ref": "repo://runtime/omo/event-ledger.sqlite3",
            "event_count": total,
            "integrity": {"ok": True, "total": total},
        },
    }


class PersonalValueProjectionTests(unittest.TestCase):
    def test_thirty_advisory_rows_count_as_zero_when_ledger_has_no_episode(self):
        advisory = {
            "schema": "panel-value/v1",
            "state": "proven",
            "samples": {"records": 30, "qualifying": 30, "accepted": 30},
            "thresholds": [{"key": "samples", "current": 30, "met": True}],
            "evidence": [{"run_id": f"batch-{index}"} for index in range(30)],
        }

        projected = project_panel_value(_truth(), advisory)

        self.assertEqual(projected["state"], "not_proven")
        self.assertEqual(projected["samples"]["records"], 0)
        self.assertEqual(projected["samples"]["qualifying"], 0)
        self.assertEqual(projected["advisory"]["samples"]["qualifying"], 30)
        self.assertIn("no_episodes_observed", projected["state_reason"])

    def test_only_passed_ledger_truth_projects_proven(self):
        projected = project_panel_value(
            _truth(status="proven", total=30, qualifying=30), {}
        )

        self.assertEqual(projected["state"], "proven")
        self.assertEqual(projected["samples"]["records"], 30)
        self.assertEqual(projected["samples"]["qualifying"], 30)
        self.assertTrue(projected["thresholds"][0]["met"])

    def test_unprovable_truth_never_inherits_advisory_state(self):
        truth = _truth(status="unprovable")
        truth["reason"] = "ledger_observation_failed"

        projected = project_panel_value(truth, {"state": "proven"})

        self.assertEqual(projected["state"], "unprovable")
        self.assertEqual(projected["state_reason"][0], "ledger_observation_failed")
        self.assertIn("no_episodes_observed", projected["state_reason"])


class PersonalValueCollectorTests(unittest.TestCase):
    def test_missing_explicit_code_root_fails_closed_without_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            collector = PersonalValueCollector(
                code_root=Path(directory) / "missing-code",
                workspace_root=Path(directory) / "workspace",
            )
            with patch("collectors.personal_value.subprocess.run") as run:
                report = collector.collect()

        self.assertFalse(report["available"])
        self.assertEqual(report["reason"], "managed_code_root_unavailable")
        run.assert_not_called()

    def test_missing_expected_revision_fails_closed_without_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code = root / "code"
            (code / "bin/bc-os").mkdir(parents=True)
            (code / "projects/omo").mkdir(parents=True)
            (code / "bin/bc-os/north_star_meter_v2.py").write_text("# meter\n")
            collector = PersonalValueCollector(
                code_root=code,
                workspace_root=root / "workspace",
            )
            with patch("collectors.personal_value.subprocess.run") as run:
                report = collector.collect()

        self.assertFalse(report["available"])
        self.assertEqual(report["reason"], "managed_code_revision_unbound")
        run.assert_not_called()

    def test_revision_mismatch_fails_closed_before_meter_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code = root / "code"
            workspace = root / "workspace"
            (code / "bin/bc-os").mkdir(parents=True)
            (code / "projects/omo").mkdir(parents=True)
            (code / "bin/bc-os/north_star_meter_v2.py").write_text("# meter\n")
            (workspace / "runtime/omo").mkdir(parents=True)
            (workspace / "runtime/omo/event-ledger.sqlite3").write_bytes(b"ledger")
            collector = PersonalValueCollector(
                code_root=code,
                workspace_root=workspace,
                expected_revision="b" * 40,
            )
            git_result = type(
                "R", (), {"returncode": 0, "stdout": "a" * 40 + "\n", "stderr": ""}
            )()
            with patch(
                "collectors.personal_value.subprocess.run", return_value=git_result
            ) as run:
                report = collector.collect()

        self.assertFalse(report["available"])
        self.assertEqual(report["reason"], "managed_code_revision_mismatch")
        self.assertEqual(run.call_count, 1)

    def test_dirty_meter_or_omo_path_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code = root / "code"
            workspace = root / "workspace"
            (code / "bin/bc-os").mkdir(parents=True)
            (code / "projects/omo").mkdir(parents=True)
            (code / "bin/bc-os/north_star_meter_v2.py").write_text("# meter\n")
            (workspace / "runtime/omo").mkdir(parents=True)
            (workspace / "runtime/omo/event-ledger.sqlite3").write_bytes(b"ledger")
            collector = PersonalValueCollector(
                code_root=code,
                workspace_root=workspace,
                expected_revision="a" * 40,
            )
            revision_result = type(
                "R", (), {"returncode": 0, "stdout": "a" * 40 + "\n", "stderr": ""}
            )()
            dirty_result = type(
                "R", (), {"returncode": 0, "stdout": " M projects/omo\n", "stderr": ""}
            )()
            with patch(
                "collectors.personal_value.subprocess.run",
                side_effect=[revision_result, dirty_result],
            ) as run:
                report = collector.collect()

        self.assertFalse(report["available"])
        self.assertEqual(report["reason"], "managed_code_root_dirty")
        self.assertEqual(run.call_count, 2)

    def test_valid_meter_output_is_projected_and_binds_code_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code = root / "code"
            workspace = root / "workspace"
            (code / "bin/bc-os").mkdir(parents=True)
            (code / "projects/omo").mkdir(parents=True)
            (code / "bin/bc-os/north_star_meter_v2.py").write_text("# meter\n")
            (workspace / "runtime/omo").mkdir(parents=True)
            (workspace / "runtime/omo/event-ledger.sqlite3").write_bytes(b"ledger")
            truth = _truth()

            def fake_run(command, **kwargs):
                if command[:3] == ["git", "-C", str(code)]:
                    stdout = "a" * 40 + "\n" if "rev-parse" in command else ""
                    return type(
                        "R", (), {"returncode": 0, "stdout": stdout, "stderr": ""}
                    )()
                return type(
                    "R",
                    (),
                    {"returncode": 0, "stdout": json.dumps(truth), "stderr": ""},
                )()

            collector = PersonalValueCollector(
                code_root=code,
                workspace_root=workspace,
                expected_revision="a" * 40,
            )
            with patch(
                "collectors.personal_value.subprocess.run", side_effect=fake_run
            ):
                report = collector.collect()

        self.assertTrue(report["available"])
        self.assertEqual(report["code_revision"], "a" * 40)
        self.assertEqual(report["value_truth"]["metrics"]["total_episodes"], 0)


if __name__ == "__main__":
    unittest.main()
