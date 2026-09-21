"""Environment evidence collector — reads execution environment data."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector
from collectors.registry import register

APP = Path(__file__).resolve().parent.parent
WORKSPACE = Path("/Users/xiamingxing/Workspace")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("environment_evidence", timeout=30)
class EnvironmentEvidenceCollector(DataCollector):

    name = "environment_evidence"

    def collect(self) -> dict:
        cache_path = APP / "execution-environment-sources.json"
        cached = None
        if cache_path.exists():
            try:
                cached = json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        try:
            proc = subprocess.run(
                ["python3", "-B", "bin/gac/meta-doctor.py", "--json"],
                capture_output=True, text=True, timeout=25,
            )
            ok = proc.returncode == 0
            try:
                live = json.loads(proc.stdout) if ok else {}
            except Exception:
                live = {}
        except Exception:
            ok = False
            live = {}

        return {
            "status": "OK" if ok else "FAIL",
            "live": live if isinstance(live, dict) else {},
            "cached": cached if isinstance(cached, dict) else {},
            "workspace_exists": WORKSPACE.exists(),
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return data.get("status") in ("OK", "FAIL")
