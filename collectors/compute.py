"""Compute collector — reads AetherForge compute engine health."""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone

from collectors.base import DataCollector, CollectionError
from collectors.registry import register


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("compute", timeout=10)
class ComputeCollector(DataCollector):

    name = "compute"

    def collect(self) -> dict:
        try:
            req = urllib.request.Request(
                "http://127.0.0.1:8000/health",
                headers={"User-Agent": "zhixing-observer/1.0"},
            )
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                data = json.loads(resp.read().decode())
        except Exception as exc:
            return {"status": "UNAVAILABLE", "error": type(exc).__name__, "observed_at": _now()}

        ep = data.get("engine_pool", {})
        return {
            "status": data.get("status", "unknown"),
            "default_model": data.get("default_model", "unknown"),
            "model_count": ep.get("model_count", 0),
            "loaded_count": ep.get("loaded_count", 0),
            "current_model_memory_gb": round(ep.get("current_model_memory", 0) / (1024**3), 2),
            "final_ceiling_gb": round(ep.get("final_ceiling", 0) / (1024**3), 2),
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("status"), str)
