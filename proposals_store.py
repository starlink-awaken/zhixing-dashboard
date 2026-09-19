"""Sovereign Agent Proposals Store.

Manages agent-submitted intent proposals, ensuring physical workspace isolation
while enabling sovereign review and one-click adjudication by Sovereign Owner (Principal).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
import uuid

logger = logging.getLogger("proposals_store")

PROPOSAL_TYPES = {
    "scene_card_promotion",  # 场景卡生命周期晋级
    "bet_unblock",          # BET 阻断自愈补丁
    "drift_patch",          # 架构漂移修复
    "knowledge_note",       # 经验与踩坑结晶
    "self_healing",         # 主动自愈闭环提案
    "general"               # 通用主权意图提报
}

VERDICTS = {"approved", "rejected", "amended"}


class ProposalStore:
    """Stores and manages agent proposals under dashboard sandbox."""

    def __init__(self, storage_dir: Optional[Path] = None):
        if storage_dir is None:
            self.storage_dir = Path(__file__).resolve().parent / "proposals"
        else:
            self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _generate_id(self) -> str:
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        rand_str = uuid.uuid4().hex[:6]
        return f"prop-{date_str}-{rand_str}"

    def submit(
        self,
        agent_id: str,
        proposal_type: str,
        title: str,
        description: str,
        payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Submit a new proposal from an AI agent."""
        if proposal_type not in PROPOSAL_TYPES:
            proposal_type = "general"

        proposal_id = self._generate_id()
        now_iso = datetime.now(timezone.utc).isoformat()

        doc = {
            "id": proposal_id,
            "agent_id": agent_id or "autonomous-agent",
            "proposal_type": proposal_type,
            "title": (title or "未命名提案").strip(),
            "description": (description or "").strip(),
            "payload": payload or {},
            "status": "pending",
            "created_at": now_iso,
            "adjudicated_at": None,
            "adjudicator": None,
            "reviewer_note": None
        }

        file_path = self.storage_dir / f"{proposal_id}.json"
        file_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return doc

    def get_proposal(self, proposal_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a specific proposal by ID."""
        file_path = self.storage_dir / f"{proposal_id}.json"
        if not file_path.is_file():
            return None
        try:
            return json.loads(file_path.read_text(encoding="utf-8"))
        except Exception as err:
            logger.warning("Failed to read proposal %s: %s", proposal_id, err)
            return None

    def list_proposals(self, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List proposals, optionally filtered by status ('pending', 'approved', etc.)."""
        results = []
        for file_path in sorted(self.storage_dir.glob("prop-*.json"), reverse=True):
            try:
                doc = json.loads(file_path.read_text(encoding="utf-8"))
                if status and status != "all" and doc.get("status") != status:
                    continue
                results.append(doc)
                if len(results) >= limit:
                    break
            except Exception:
                continue
        return results

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics of proposals."""
        all_props = self.list_proposals(status="all", limit=500)
        pending = [p for p in all_props if p.get("status") == "pending"]
        approved = [p for p in all_props if p.get("status") == "approved"]
        rejected = [p for p in all_props if p.get("status") == "rejected"]
        return {
            "total_count": len(all_props),
            "pending_count": len(pending),
            "approved_count": len(approved),
            "rejected_count": len(rejected),
            "recent_pending": pending[:5],
            "recent_adjudicated": (approved + rejected)[:5]
        }

    def adjudicate(
        self,
        proposal_id: str,
        verdict: str,
        reviewer_note: str = "",
        adjudicator: str = "Principal"
    ) -> Dict[str, Any]:
        """Adjudicate a proposal by the Sovereign Owner."""
        if verdict not in VERDICTS:
            raise ValueError(f"Invalid verdict '{verdict}'. Must be one of {VERDICTS}")

        doc = self.get_proposal(proposal_id)
        if not doc:
            raise KeyError(f"Proposal '{proposal_id}' not found")

        doc["status"] = verdict
        doc["adjudicated_at"] = datetime.now(timezone.utc).isoformat()
        doc["adjudicator"] = adjudicator
        doc["reviewer_note"] = reviewer_note

        import hashlib
        basis = f"{proposal_id}:{verdict}:{adjudicator}:{doc.get('adjudicated_at')}:{reviewer_note}"
        doc["audit_digest"] = f"sha256:{hashlib.sha256(basis.encode('utf-8')).hexdigest()}"

        file_path = self.storage_dir / f"{proposal_id}.json"
        file_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return doc
