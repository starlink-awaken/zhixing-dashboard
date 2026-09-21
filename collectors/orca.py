"""Orca collector — reads ORCA status."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

APP = Path(__file__).resolve().parent.parent


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("orca", timeout=70)
class OrcaCollector(DataCollector):

    name = "orca"

    def collect(self) -> dict:
        cache_path = APP / "orca_status_cache.json"
        if cache_path.exists():
            try:
                data = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("status"):
                    data["observed_at"] = _now()
                    data["source"] = "cache"
                    return data
            except Exception:
                pass

        try:
            result = subprocess.run(
                ["orca", "status", "--json"],
                capture_output=True, text=True, timeout=60,
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                data["observed_at"] = _now()
                data["source"] = "live"
                return data
        except Exception:
            pass

        return {"status": "UNAVAILABLE", "observed_at": _now(), "source": "none"}

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("status"), str)
