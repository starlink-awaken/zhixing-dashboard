"""Agent Brief collector — extracts authoritative governance facts for dashboard (BET-Y2Q2-T8-03).

Provides:
- agent_visibility: Gate pass ratios and system health
- next_actions: Prioritized next 3 actionable tasks
- safety_boundaries: Active sovereign safety rails
"""

from __future__ import annotations

import json
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

WORKSPACE = Path("/Users/xiamingxing/Workspace")
BRIEF_PATH = WORKSPACE / "runtime" / "dashboard" / "agent-brief.json"


@register("agent_brief", timeout=10)
class AgentBriefCollector(DataCollector):
    """Collects authoritative agent brief facts from workspace runtime."""

    name = "agent_brief"

    def collect(self) -> dict:
        if not BRIEF_PATH.is_file():
            return {
                "available": False,
                "agent_visibility": {"gates_passing": 0, "gates_total": 0},
                "next_actions": [],
                "safety_boundaries": [
                    "主工作区只读，凡改动必 worktree",
                    "未经授权禁止修改生产环境",
                ],
                "observed_at": None,
            }

        try:
            raw = json.loads(BRIEF_PATH.read_text(encoding="utf-8"))
        except Exception as exc:
            raise CollectionError("agent_brief", f"Failed to parse agent-brief.json: {exc}")

        health = raw.get("health") if isinstance(raw.get("health"), dict) else {}
        actions = raw.get("next_actions") if isinstance(raw.get("next_actions"), list) else []
        boundaries = raw.get("safety_boundaries") if isinstance(raw.get("safety_boundaries"), list) else []

        return {
            "available": True,
            "agent_visibility": health,
            "next_actions": actions,
            "safety_boundaries": boundaries,
            "observed_at": raw.get("generated_at") or raw.get("observed_at"),
        }

    def validate(self, data: dict) -> bool:
        """Validate well-formed agent brief payload."""
        if not isinstance(data, dict):
            return False
        return (
            "agent_visibility" in data
            and isinstance(data.get("next_actions"), list)
            and isinstance(data.get("safety_boundaries"), list)
        )
