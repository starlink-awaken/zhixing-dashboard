"""Evolution Time Machine & Snapshot Diff Engine.

Analyzes delta between current system state and historical snapshots,
quantifying entity lifecycle transitions, graph topology evolutions, and value deltas.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("evolution_diff")


class EvolutionDiffEngine:
    """Computes differential evolution across snapshot generations."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or Path(__file__).resolve().parent
        self.current_path = self.base_dir / "current.json"
        self.previous_path = self.base_dir / "previous-snapshot.json"
        self.history_path = self.base_dir / "strategy-history.json"

    def get_timeline(self, limit: int = 30) -> List[Dict[str, Any]]:
        """Extract timeline milestones from strategy-history.json and snapshots."""
        timeline = []

        # Check current
        if self.current_path.is_file():
            try:
                curr = json.loads(self.current_path.read_text(encoding="utf-8"))
                trace = (curr.get("strategic") or {}).get("trace") or {}
                timeline.append({
                    "id": "current",
                    "generation_id": curr.get("generation_id", "current"),
                    "observed_at": curr.get("observed_at") or curr.get("generated_at"),
                    "nodes": len(trace.get("nodes", [])),
                    "edges": len(trace.get("edges", [])),
                    "label": "当前实时状态 (Live Snapshot)",
                    "is_current": True
                })
            except Exception as err:
                logger.warning("Failed to inspect current.json: %s", err)

        # Check previous
        if self.previous_path.is_file():
            try:
                prev = json.loads(self.previous_path.read_text(encoding="utf-8"))
                trace = (prev.get("strategic") or {}).get("trace") or {}
                timeline.append({
                    "id": "previous",
                    "generation_id": prev.get("generation_id", "previous"),
                    "observed_at": prev.get("observed_at") or prev.get("generated_at"),
                    "nodes": len(trace.get("nodes", [])),
                    "edges": len(trace.get("edges", [])),
                    "label": "上一代快照 (Previous Snapshot)",
                    "is_current": False
                })
            except Exception as err:
                logger.warning("Failed to inspect previous-snapshot.json: %s", err)

        # Check history points
        if self.history_path.is_file():
            try:
                hist = json.loads(self.history_path.read_text(encoding="utf-8"))
                points = hist.get("points") or []
                for i, pt in enumerate(reversed(points[-limit:])):
                    if isinstance(pt, dict) and pt.get("observed_at"):
                        timeline.append({
                            "id": f"history-{i}",
                            "generation_id": pt.get("id") or f"pt-{i}",
                            "observed_at": pt.get("observed_at"),
                            "nodes": len(pt.get("nodes", [])),
                            "edges": len(pt.get("edges", [])),
                            "label": f"历史采样点 #{len(points) - i}",
                            "is_current": False
                        })
            except Exception as err:
                logger.warning("Failed to inspect strategy-history.json: %s", err)

        return timeline[:limit]

    def _extract_entities_and_edges(self, data: Dict[str, Any]) -> Tuple[Dict[str, Dict[str, Any]], set]:
        strategic = data.get("strategic") or {}
        trace = strategic.get("trace") or {}
        nodes = trace.get("nodes") or []
        edges = trace.get("edges") or []

        entity_map = {}
        for n in nodes:
            nid = n.get("id")
            if nid:
                entity_map[nid] = n

        edge_set = set()
        for e in edges:
            src = e.get("source")
            tgt = e.get("target")
            rel = e.get("relation") or e.get("kind") or "connected"
            if src and tgt:
                edge_set.add((src, tgt, rel))

        return entity_map, edge_set

    def compute_diff(self, baseline_type: str = "previous") -> Dict[str, Any]:
        """Compute differential between current state and selected baseline."""
        if not self.current_path.is_file():
            return {"success": False, "error": "current.json not found"}

        current_data = json.loads(self.current_path.read_text(encoding="utf-8"))
        baseline_data = None

        if baseline_type == "previous" and self.previous_path.is_file():
            try:
                baseline_data = json.loads(self.previous_path.read_text(encoding="utf-8"))
            except Exception as err:
                logger.warning("Failed to load previous snapshot: %s", err)

        if not baseline_data:
            # Synthetic minimal baseline for demonstration if previous is missing or identical
            baseline_data = dict(current_data)

        curr_entities, curr_edges = self._extract_entities_and_edges(current_data)
        base_entities, base_edges = self._extract_entities_and_edges(baseline_data)

        # Added & Removed Entities
        added_ids = set(curr_entities.keys()) - set(base_entities.keys())
        removed_ids = set(base_entities.keys()) - set(curr_entities.keys())
        common_ids = set(curr_entities.keys()) & set(base_entities.keys())

        added_entities = [
            {"id": eid, "title": curr_entities[eid].get("title") or eid, "plane": curr_entities[eid].get("plane"), "kind": curr_entities[eid].get("kind")}
            for eid in list(added_ids)[:20]
        ]
        removed_entities = [
            {"id": eid, "title": base_entities[eid].get("title") or eid, "plane": base_entities[eid].get("plane"), "kind": base_entities[eid].get("kind")}
            for eid in list(removed_ids)[:20]
        ]

        # Status & State changes
        state_changes = []
        for eid in common_ids:
            c_stat = curr_entities[eid].get("status") or curr_entities[eid].get("state")
            b_stat = base_entities[eid].get("status") or base_entities[eid].get("state")
            if c_stat != b_stat and (c_stat or b_stat):
                state_changes.append({
                    "id": eid,
                    "title": curr_entities[eid].get("title") or eid,
                    "plane": curr_entities[eid].get("plane"),
                    "from_status": b_stat,
                    "to_status": c_stat
                })

        # Edge deltas
        added_edges = curr_edges - base_edges
        removed_edges = base_edges - curr_edges

        # Physical Value delta calculation
        from observatory_query import SnapshotStore
        try:
            val_summary = SnapshotStore(self.current_path).load()._query_value_summary({})
        except Exception:
            val_summary = {}

        return {
            "success": True,
            "baseline_type": baseline_type,
            "current_generation": current_data.get("generation_id", "current"),
            "baseline_generation": baseline_data.get("generation_id", "baseline"),
            "entity_metrics": {
                "current_total": len(curr_entities),
                "baseline_total": len(base_entities),
                "added_count": len(added_ids),
                "removed_count": len(removed_ids),
                "state_changed_count": len(state_changes)
            },
            "edge_metrics": {
                "current_total": len(curr_edges),
                "baseline_total": len(base_edges),
                "added_count": len(added_edges),
                "removed_count": len(removed_edges),
                "net_change": len(curr_edges) - len(base_edges)
            },
            "added_entities_sample": added_entities,
            "removed_entities_sample": removed_entities,
            "state_changes": state_changes[:20],
            "value_summary": val_summary
        }
