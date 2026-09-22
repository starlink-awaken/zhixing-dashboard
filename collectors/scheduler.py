"""Scheduler collector — reads scheduler compile status."""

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
        raise RuntimeError(f"Command failed: {result.stderr[:200]}")
    return result.stdout.strip()


@register("scheduler", timeout=30)
class SchedulerCollector(DataCollector):
    name = "scheduler"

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
                    "bin/scheduler-compile.py",
                    "--check",
                    "--json",
                ],
                timeout=15,
                cwd=root,
            )
            obj = json.loads(raw)
        except Exception as exc:
            raise CollectionError("scheduler", str(exc))

        if not isinstance(obj, dict):
            raise CollectionError("scheduler", "scheduler check returned non-dict")
        if obj.get("ok") is not True:
            raise CollectionError("scheduler", f"scheduler check ok={obj.get('ok')}")

        return {
            "state": "OBSERVED",
            "ok": obj.get("ok", False),
            "errors": obj.get("errors", []) if isinstance(obj.get("errors"), list) else [],
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("ok"), bool)
