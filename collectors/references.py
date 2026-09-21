"""References collector — reads reference cell and reconciliation data."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

WORKSPACE = Path("/Users/xiamingxing/Workspace")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("references", timeout=30)
class ReferencesCollector(DataCollector):

    name = "references"

    def collect(self) -> dict:
        ref_cell_path = APP / "reference-cell-sources.json"
        reconciliation_path = APP / "reconciliation-candidates.json"

        ref_cell = self._read_json(ref_cell_path)
        reconciliation = self._read_json(reconciliation_path)

        return {
            "state": "OBSERVED",
            "reference_cell": ref_cell if isinstance(ref_cell, dict) else {},
            "reconciliation_candidates": reconciliation if isinstance(reconciliation, list) else [],
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("reference_cell"), dict)

    @staticmethod
    def _read_json(path: Path) -> dict | list | None:
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None


APP = Path(__file__).resolve().parent.parent
