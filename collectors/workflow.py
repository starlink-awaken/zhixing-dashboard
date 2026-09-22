"""Workflow collector — reads agent workflow run data."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

DEFAULT_WORKSPACE_ROOT = Path("/Users/xiamingxing/Workspace")


def workspace_root() -> Path:
    """Resolve the one OMO workspace used by this collector."""
    configured = os.environ.get("ZX_DASHBOARD_WORKSPACE_ROOT")
    return Path(configured).expanduser().resolve() if configured else DEFAULT_WORKSPACE_ROOT


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_cmd(argv: list[str], timeout: int = 20, cwd: Path | None = None) -> str:
    result = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=cwd,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(argv)}: {result.stderr[:200]}")
    return result.stdout.strip()


@register("workflow", timeout=48)
class WorkflowCollector(DataCollector):
    """Collects agent workflow run data."""

    name = "workflow"

    def collect(self) -> dict:
        root = workspace_root()
        try:
            raw = _run_cmd(
                [
                    str(root / "bin/gac/managed-python"),
                    "run",
                    "--profile",
                    "pyyaml",
                    "--",
                    "bin/agent-workflow.py",
                    "observe",
                    "--json",
                ],
                timeout=20,
                cwd=root,
            )
            obj = json.loads(raw)
        except Exception as exc:
            raise CollectionError("workflow", f"workflow observe failed: {exc}")

        if not isinstance(obj, dict):
            raise CollectionError("workflow", "workflow observe returned non-dict")
        if obj.get("ok") is not True:
            raise CollectionError("workflow", f"workflow observe ok={obj.get('ok')}")

        run_count = obj.get("run_count")
        lock_count = obj.get("lock_count")
        findings = obj.get("findings", [])
        if not isinstance(run_count, int) or not isinstance(lock_count, int):
            raise CollectionError(
                "workflow", "workflow observe schema changed (run_count/lock_count)"
            )

        run_dir = root / ".omo/_delivery/agent-workflows/runs"
        runs = []
        if run_dir.is_dir():
            run_files = sorted(run_dir.glob("*.yaml"))
            if len(run_files) > 2000:
                raise CollectionError("workflow", "Workflow run inventory exceeds budget (2000)")
            for run_file in run_files[:2000]:
                try:
                    import yaml
                    data = yaml.safe_load(run_file.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        runs.append(
                            {
                                "id": data.get("id") or data.get("run_id"),
                                "status": data.get("status", "unknown"),
                                "started_at": data.get("started_at"),
                                "completed_at": data.get("completed_at"),
                            }
                        )
                except Exception:
                    continue

        return {
            "state": "OBSERVED",
            "run_count": run_count,
            "lock_count": lock_count,
            "findings": findings if isinstance(findings, list) else [],
            "runs": runs,
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        if not isinstance(data.get("run_count"), int):
            return False
        if not isinstance(data.get("lock_count"), int):
            return False
        if not isinstance(data.get("findings"), list):
            return False
        return True
