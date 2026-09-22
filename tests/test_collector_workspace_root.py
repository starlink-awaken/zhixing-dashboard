"""Execution-root contracts for the A9 workflow and scheduler collectors."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors.base import CollectionError
from collectors.scheduler import DEFAULT_WORKSPACE_ROOT as SCHEDULER_DEFAULT_ROOT
from collectors.scheduler import SchedulerCollector, workspace_root as scheduler_root
from collectors.scheduler import _run_cmd as scheduler_run_cmd
from collectors.workflow import DEFAULT_WORKSPACE_ROOT as WORKFLOW_DEFAULT_ROOT
from collectors.workflow import WorkflowCollector, workspace_root as workflow_root
from collectors.workflow import _run_cmd as workflow_run_cmd


class WorkspaceRootContractTests(unittest.TestCase):
    def test_default_is_single_omo_control_plane(self) -> None:
        self.assertEqual(WORKFLOW_DEFAULT_ROOT, Path("/Users/xiamingxing/Workspace"))
        self.assertEqual(SCHEDULER_DEFAULT_ROOT, Path("/Users/xiamingxing/Workspace"))

    def test_override_is_resolved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            expected = Path(directory).resolve()
            for resolver in (workflow_root, scheduler_root):
                with patch.dict(os.environ, {"ZX_DASHBOARD_WORKSPACE_ROOT": directory}):
                    self.assertEqual(resolver(), expected)


class RunCommandContractTests(unittest.TestCase):
    def test_workflow_command_uses_requested_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            result = MagicMock(returncode=0, stdout="{}", stderr="")
            with patch("collectors.workflow.subprocess.run", return_value=result) as run:
                self.assertEqual(workflow_run_cmd(["true"], cwd=root), "{}")
            self.assertEqual(run.call_args.kwargs.get("cwd"), root)

    def test_scheduler_command_uses_requested_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            result = MagicMock(returncode=0, stdout="{}", stderr="")
            with patch("collectors.scheduler.subprocess.run", return_value=result) as run:
                self.assertEqual(scheduler_run_cmd(["true"], cwd=root), "{}")
            self.assertEqual(run.call_args.kwargs.get("cwd"), root)


class WorkflowCollectorRootTests(unittest.TestCase):
    def test_collect_uses_managed_runtime_and_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            payload = {
                "ok": True,
                "decision": "continue",
                "run_count": 2,
                "lock_count": 1,
                "findings": [],
            }
            env = {"ZX_DASHBOARD_WORKSPACE_ROOT": str(root)}
            with patch.dict(os.environ, env), patch(
                "collectors.workflow._run_cmd", return_value=json.dumps(payload)
            ) as command:
                data = WorkflowCollector().collect()
            expected = [
                str(root / "bin/gac/managed-python"),
                "run", "--profile", "pyyaml", "--",
                "bin/agent-workflow.py", "observe", "--json",
            ]
            self.assertEqual(command.call_args.args[0], expected)
            self.assertEqual(command.call_args.kwargs.get("cwd"), root)
            self.assertEqual(data["run_count"], 2)
            self.assertEqual(data["lock_count"], 1)
            self.assertEqual(data["runs"], [])

    def test_collect_reads_inventory_from_same_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            run_dir = root / ".omo/_delivery/agent-workflows/runs"
            run_dir.mkdir(parents=True)
            (run_dir / "run.yaml").write_text(
                "id: observed-run\nstatus: closed\n", encoding="utf-8"
            )
            payload = {"ok": True, "run_count": 1, "lock_count": 0, "findings": []}
            with patch.dict(os.environ, {"ZX_DASHBOARD_WORKSPACE_ROOT": str(root)}), patch(
                "collectors.workflow._run_cmd", return_value=json.dumps(payload)
            ):
                data = WorkflowCollector().collect()
            self.assertEqual(data["runs"][0]["id"], "observed-run")

    def test_workflow_ok_false_is_fail_closed(self) -> None:
        with patch.dict(os.environ, {"ZX_DASHBOARD_WORKSPACE_ROOT": "/tmp"}), patch(
            "collectors.workflow._run_cmd", return_value='{"ok": false}'
        ):
            with self.assertRaises(CollectionError):
                WorkflowCollector().collect()


class SchedulerCollectorRootTests(unittest.TestCase):
    def test_collect_uses_managed_runtime_and_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            with patch.dict(os.environ, {"ZX_DASHBOARD_WORKSPACE_ROOT": str(root)}), patch(
                "collectors.scheduler._run_cmd",
                return_value='{"ok": true, "errors": []}',
            ) as command:
                data = SchedulerCollector().collect()
            expected = [
                str(root / "bin/gac/managed-python"),
                "run", "--profile", "pyyaml", "--",
                "bin/scheduler-compile.py", "--check", "--json",
            ]
            self.assertEqual(command.call_args.args[0], expected)
            self.assertEqual(command.call_args.kwargs.get("cwd"), root)
            self.assertIs(data["ok"], True)

    def test_scheduler_ok_false_is_fail_closed(self) -> None:
        with patch.dict(os.environ, {"ZX_DASHBOARD_WORKSPACE_ROOT": "/tmp"}), patch(
            "collectors.scheduler._run_cmd", return_value='{"ok": false}'
        ):
            with self.assertRaises(CollectionError):
                SchedulerCollector().collect()

    def test_scheduler_non_dict_is_fail_closed(self) -> None:
        with patch.dict(os.environ, {"ZX_DASHBOARD_WORKSPACE_ROOT": "/tmp"}), patch(
            "collectors.scheduler._run_cmd", return_value='[]'
        ):
            with self.assertRaises(CollectionError):
                SchedulerCollector().collect()


if __name__ == "__main__":
    unittest.main()
