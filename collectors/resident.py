"""Resident collector — reads resident agent sentinel data."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

WORKSPACE = Path("/Users/xiamingxing/Workspace")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("resident", timeout=48)
class ResidentCollector(DataCollector):
    """Collects resident agent sentinel/watermark data."""

    name = "resident"

    def collect(self) -> dict:
        sentinels_dir = WORKSPACE / ".omo/_delivery/resident-orchestrator/watermarks"
        sentinels = {}

        if sentinels_dir.is_dir():
            for f in sorted(sentinels_dir.glob("resident-*.json")):
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        sentinels[f.stem.replace("resident-", "")] = {
                            "status": data.get("status", "UNKNOWN"),
                            "last_tick": data.get("last_tick"),
                            "healthy": data.get("healthy", False),
                        }
                except Exception:
                    continue

        # Determine overall health
        total = len(sentinels)
        healthy = sum(1 for s in sentinels.values() if s.get("healthy"))

        return {
            "state": "OBSERVED",
            "sentinels": sentinels,
            "total": total,
            "healthy": healthy,
            "unhealthy": total - healthy,
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        if not isinstance(data.get("sentinels"), dict):
            return False
        if not isinstance(data.get("total"), int):
            return False
        return True
