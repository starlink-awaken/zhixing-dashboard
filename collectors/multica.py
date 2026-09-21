"""Multica collector — reads Multica runtime/agent/squad data."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone

from collectors.base import DataCollector, CollectionError
from collectors.registry import register


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("multica", timeout=62)
class MulticaCollector(DataCollector):

    name = "multica"

    def collect(self) -> dict:
        result = {}
        for entity in ["runtime", "agent", "squad"]:
            try:
                proc = subprocess.run(
                    ["multica", entity, "list", "--output", "json"],
                    capture_output=True, text=True, timeout=30,
                )
                if proc.returncode == 0:
                    result[entity] = json.loads(proc.stdout)
                else:
                    result[entity] = None
            except Exception:
                result[entity] = None

        return {
            "state": "OBSERVED",
            "runtime": result.get("runtime"),
            "agents": result.get("agent"),
            "squads": result.get("squad"),
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("runtime"), (dict, type(None)))
