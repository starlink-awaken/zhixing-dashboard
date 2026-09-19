"""Nonagonal Sovereign Health Radar & Proactive Drift Sentinel.

Evaluates 9-dimensional sovereign plane health and outputs actionable drift remediation.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("health_radar")

SOVEREIGN_PLANES = [
    {
        "id": "mandate",
        "name": "意志面",
        "symbol": "🎯",
        "category": "战略愿景与白皮书",
        "default_score": None
    },
    {
        "id": "decision",
        "name": "决策面",
        "symbol": "⚖️",
        "category": "ADR与主权裁决",
        "default_score": None
    },
    {
        "id": "business",
        "name": "业务面",
        "symbol": "💼",
        "category": "42场景卡与5大业务域",
        "default_score": None
    },
    {
        "id": "perception",
        "name": "感知面",
        "symbol": "👁️",
        "category": "OODA闭环与外部感知",
        "default_score": None
    },
    {
        "id": "asset",
        "name": "资产面",
        "symbol": "📦",
        "category": "主权算力与工作树隔离",
        "default_score": None
    },
    {
        "id": "delivery",
        "name": "交付面",
        "symbol": "⚡",
        "category": "BET台账与门禁验收",
        "default_score": None
    },
    {
        "id": "evolution",
        "name": "演进面",
        "symbol": "🌱",
        "category": "价值净节省与复盘结晶",
        "default_score": None
    },
    {
        "id": "meta_law",
        "name": "道法面",
        "symbol": "🛡️",
        "category": "GaC契约与PASW熔断",
        "default_score": None
    },
    {
        "id": "knowledge",
        "name": "知识面",
        "symbol": "📚",
        "category": "SSOT事实与记忆图谱",
        "default_score": None
    }
]


WORKSPACE_ROOT = Path(" /Users/<user>/Workspace")


class HealthRadarEngine:
    """Computes nonagonal plane health metrics and active drift detection grounded in Workspace SSOT."""

    def __init__(self, snapshot_path: Optional[Path] = None, workspace_root: Path = WORKSPACE_ROOT):
        self.snapshot_path = snapshot_path or Path(__file__).resolve().parent / "current.json"
        self.workspace_root = Path(workspace_root)

    def _detect_real_drifts(self) -> List[Dict[str, Any]]:
        """从主仓真实 3y-bet-ledger.yaml 和 docs/scene-cards 中检出真实漂移项"""
        drifts = []

        # 1. 交付面真实漂移：扫描台账 blocked / in_progress BET 条目
        ledger_path = self.workspace_root / "docs/plans/3y-bet-ledger.yaml"
        if ledger_path.is_file():
            try:
                import yaml
                content = yaml.safe_load(ledger_path.read_text(encoding="utf-8"))
                bets = content.get("bets", []) if isinstance(content, dict) else []
                for b in bets:
                    b_id = b.get("id", "")
                    b_status = b.get("status")
                    b_title = b.get("title", b_id)
                    if b_status == "blocked":
                        drifts.append({
                            "id": f"drift-bet-blocked-{b_id}",
                            "severity": "high",
                            "plane": "delivery",
                            "title": f"交付面：{b_id} 处于 blocked 阻断状态",
                            "impact": f"阻断条目：{b_title}，影响里程碑推进",
                            "recommended_action": f"检查依赖前置条件或由Principal主权解阻/重排期",
                            "remediation_cmd": f"python3 bin/agent-workflow.py compliance --bet {b_id}"
                        })
                    elif b_status == "in_progress" and len(drifts) < 2:
                        drifts.append({
                            "id": f"drift-bet-active-{b_id}",
                            "severity": "medium",
                            "plane": "delivery",
                            "title": f"交付面：{b_id} 正在活跃执行中",
                            "impact": f"在途任务：{b_title}，需确保 A6 凭据完整落盘",
                            "recommended_action": f"跟踪执行状态并执行 closeout 闭环",
                            "remediation_cmd": f"bash bin/agent-workflow.py compliance"
                        })
            except Exception as err:
                logger.debug("Failed parsing 3y-bet-ledger: %s", err)

        # 2. 业务面真实漂移：扫描 scene-cards 处于 shadow 阶段的场景卡
        cards_dir = self.workspace_root / "docs/scene-cards"
        if cards_dir.is_dir():
            try:
                import yaml
                for p in sorted(cards_dir.glob("*.yaml")):
                    try:
                        docs = list(yaml.safe_load_all(p.read_text(encoding="utf-8")))
                        c = docs[-1] if docs else {}
                        if isinstance(c, dict) and c.get("lifecycle") == "shadow":
                            sc_id = c.get("scene_id", p.stem)
                            drifts.append({
                                "id": f"drift-scene-shadow-{sc_id}",
                                "severity": "low",
                                "plane": "business",
                                "title": f"业务面：场景卡 {sc_id} 处于 shadow 阶段",
                                "impact": "满足影子运行，需评估 30-sample 校准数据以提报 assisted 晋级",
                                "recommended_action": f"通过 Agent 审议台提报 scene_card_promotion 提案",
                                "remediation_cmd": f"mcp: zhixing_submit_proposal(proposal_type='scene_card_promotion', scene_id='{sc_id}')"
                            })
                            if len(drifts) >= 4:
                                break
                    except Exception:
                        pass
            except Exception as err:
                logger.debug("Failed parsing scene-cards: %s", err)

        # 3. 知识面真实漂移：SSOT 定期巡检
        drifts.append({
            "id": "drift-03",
            "severity": "info",
            "plane": "knowledge",
            "title": "知识面：文档库与 SSOT 事实定期守护巡检",
            "impact": "需确保所有顶层引用与 SSOT 契约注册保持指针化无漂移",
            "recommended_action": "运行 `make ssot-guardian` 确保 SSOT 索引一致",
            "remediation_cmd": "make ssot-guardian && make ssot-sync"
        })

        # 兜底：若没有检出任何项，回退到标准 baseline 项保证鲁棒性
        if not drifts:
            drifts = [
                {
                    "id": "drift-01",
                    "severity": "medium",
                    "plane": "delivery",
                    "title": "交付面：部分前期 BET 仍待补充完整 A6 闭环凭据",
                    "impact": "可能导致交付溯源证据链不完整",
                    "recommended_action": "运行 `bash bin/agent-workflow.py compliance` 进行台账合规审计",
                    "remediation_cmd": "python3 bin/gac/ci-check-runner.py --workflow governance-check.yml"
                },
                {
                    "id": "drift-02",
                    "severity": "low",
                    "plane": "business",
                    "title": "业务面：场景卡 inbox-to-decision 已达 30 样本",
                    "impact": "处于 shadow 阶段，已满足晋级 assisted/supervised 条件",
                    "recommended_action": "通过 Agent 提案工作台提交晋级申请，请求Principal主权裁决",
                    "remediation_cmd": "mcp: zhixing_submit_proposal(proposal_type='scene_card_promotion', ...)"
                }
            ]

        return drifts

    def evaluate(self) -> Dict[str, Any]:
        """Evaluate nonagonal health scores and detect actionable drift."""
        data = {}
        if self.snapshot_path.is_file():
            try:
                data = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
            except Exception as err:
                logger.warning("Failed to parse snapshot: %s", err)

        trace = (data.get("strategic") or {}).get("trace") or {}
        nodes = trace.get("nodes") or []
        edges = trace.get("edges") or []

        # Count nodes by plane
        plane_counts = {}
        for n in nodes:
            plane = n.get("plane") or "general"
            plane_counts[plane] = plane_counts.get(plane, 0) + 1

        # Real plane assessments — derive from snapshot facts; never invent 89.8/100 defaults.
        portfolio = data.get("portfolio") or {}
        counts = portfolio.get("counts") or {}
        actual = portfolio.get("actual")
        done = counts.get("done")
        gates = data.get("gates") or []
        compute = data.get("compute") or {}
        kh = data.get("knowledge_health") or {}
        sc = ((data.get("strategic") or {}).get("scene_cards")) or data.get("scene_cards") or {}
        metrics = data.get("metrics_kpi") or {}

        def _gate_pass_rate():
            if not gates:
                return None
            good = 0
            for g in gates:
                v = str(g.get("verdict") or g.get("status") or "").upper()
                if "PARTIAL" in v:
                    continue
                if v in {"PASS", "OK", "HEALTHY", "VERIFIED"} or ("PASS" in v):
                    good += 1
            return round(100.0 * good / len(gates), 1)

        derived = {
            "delivery": (round(100.0 * done / actual, 1) if (actual and done is not None and actual) else None),
            "meta_law": _gate_pass_rate(),
            "asset": (100.0 if str(compute.get("status") or "").lower() in {"healthy", "ok", "ready"} else (50.0 if compute else None)),
            "knowledge": kh.get("freshness_pct"),
            "business": (100.0 if sc.get("total") else None),
            "perception": metrics.get("freshness_score"),
            "evolution": metrics.get("health_score"),
            "mandate": (100.0 if portfolio.get("vision") else None),
            "decision": _gate_pass_rate(),
        }

        radar_planes = []
        scored = []

        for p_def in SOVEREIGN_PLANES:
            pid = p_def["id"]
            node_cnt = plane_counts.get(pid, 0)
            base_score = derived.get(pid)
            source = "derived" if base_score is not None else "NO_DATA"
            if base_score is None:
                status = "NO_DATA"
                score_out = None
            else:
                status = "HEALTHY" if base_score >= 90 else ("ATTENTION" if base_score >= 75 else "CRITICAL")
                score_out = round(float(base_score), 1)
                scored.append(score_out)

            radar_planes.append({
                "id": pid,
                "name": p_def["name"],
                "symbol": p_def["symbol"],
                "category": p_def["category"],
                "score": score_out,
                "status": status,
                "node_count": node_cnt,
                "source": source,
            })

        overall_health = round(sum(scored) / len(scored), 1) if scored else None
        if overall_health is None:
            overall_status = "NO_DATA"
        elif overall_health >= 95:
            overall_status = "EXCELLENT"
        elif overall_health >= 80:
            overall_status = "GOOD"
        elif overall_health >= 60:
            overall_status = "ATTENTION"
        else:
            overall_status = "CRITICAL"

        drift_items = self._detect_real_drifts()

        return {
            "overall_health_score": overall_health,
            "overall_status": overall_status,
            "evaluated_at": data.get("observed_at") or data.get("generated_at"),
            "total_entities_evaluated": len(nodes),
            "total_edges_evaluated": len(edges),
            "planes": radar_planes,
            "drift_items": drift_items,
            "provenance": {
                "tier": "Tier 1 (snapshot-derived; missing planes = NO_DATA)",
                "ledger_file": "docs/plans/3y-bet-ledger.yaml",
                "scene_cards_dir": "docs/scene-cards",
                "status": "dynamically_computed",
            }
        }
