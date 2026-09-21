"""Scheduler collector — reads scheduler compile status."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

WORKSPACE = Path("/Users/xiamingxing/Workspace")
PYTHON = "/Users/xiamingxing/.local/share/zhixing-dashboard/.venv/bin/python"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_cmd(argv: list[str], timeout: int = 20) -> str:
    result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {result.stderr[:200]}")
    return result.stdout.strip()


@register("scheduler", timeout=30)
class SchedulerCollector(DataCollector):

    name = "scheduler"

    def collect(self) -> dict:
        try:
            raw = _run_cmd([PYTHON, "-B", "bin/scheduler-compile.py", "--check", "--json"], timeout=15)
            obj = json.loads(raw)
        except Exception as exc:
            raise CollectionError("scheduler", str(exc))

        return {
            "state": "OBSERVED",
            "ok": obj.get("ok", False),
            "errors": obj.get("errors", []) if isinstance(obj.get("errors"), list) else [],
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("ok"), bool)
