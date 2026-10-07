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
    if len(argv) < 3 or Path(argv[-3]).name != "agent-workflow.py" or argv[-2:] != ["observe", "--json"]:
        raise CollectionError("workflow", "unsupported diagnostic command")
    result = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=cwd,
    )
    obj = parse_diagnostic(result.stdout, result.returncode)
    return json.dumps(obj)


def parse_diagnostic(raw: str | bytes, returncode: int) -> dict:
    """Accept only this read-only command's structured health diagnostics."""
    if returncode not in (0, 1):
        raise CollectionError("workflow", f"diagnostic command exit {returncode}")
    obj = json.loads(raw)
    if not isinstance(obj, dict) or type(obj.get("ok")) is not bool:
        raise CollectionError("workflow", "diagnostic schema invalid")
    if (obj.get("decision") not in {"continue", "halt", "escalate"}
            or obj["ok"] != (obj["decision"] == "continue")
            or any(type(obj.get(k)) is not int or obj[k] < 0 for k in ("run_count", "lock_count"))
            or not isinstance(obj.get("findings"), list)
            or any(not isinstance(item, dict) for item in obj["findings"])):
        raise CollectionError("workflow", "workflow observe schema invalid")
    if obj["ok"] != (returncode == 0):
        raise CollectionError("workflow", "diagnostic exit/health contradiction")
    return {**obj, "command_exit_code": returncode}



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
            decoded = json.loads(raw)
            obj = parse_diagnostic(raw, decoded.get("command_exit_code", 0) if isinstance(decoded, dict) else 0)
        except Exception as exc:
            raise CollectionError("workflow", f"workflow observe failed: {exc}")

        run_count = obj["run_count"]
        lock_count = obj["lock_count"]
        findings = obj["findings"]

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
            **obj,
            "state": "OBSERVED" if obj["ok"] else "DEGRADED",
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
