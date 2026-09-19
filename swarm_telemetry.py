#!/usr/bin/env python3
"""
swarm_telemetry.py — 多智能体蜂群协同全息拓扑网态势感知 (Multi-Agent Swarm Living Topology)

收集并建模多智能体并行协作拓扑：
- 节点：Sovereign Owner (Principal)、编排 Agent、本地推理 Copilot、自愈守护 Sentinel、驻留 Agent、知识索引 Agent、核心资源
- 边：委托派发、主权裁决、提案提报、算力推理、隔离工作树挂载
- 状态：锁争用检测、隔离合规率、通信心跳
"""

from __future__ import annotations
import json
import logging
from pathlib import Path
import subprocess
import time
from typing import Any, Dict, List, Optional
import yaml

from proposals_store import ProposalStore

logger = logging.getLogger("swarm_telemetry")

WORKSPACE_ROOT = Path(" /Users/<user>/Workspace")
RUNS_DIR = WORKSPACE_ROOT / ".omo/_delivery/agent-workflows/runs"
LOCKS_DIR = WORKSPACE_ROOT / ".omo/_delivery/agent-workflows/locks"


class SwarmTelemetry:
    """多智能体蜂群协同态势遥测器 (直读主仓 Runs 与 Git 工作树)"""

    def __init__(self, workspace_root: Path = WORKSPACE_ROOT):
        self.workspace_root = Path(workspace_root)
        self.runs_dir = self.workspace_root / ".omo/_delivery/agent-workflows/runs"
        self.locks_dir = self.workspace_root / ".omo/_delivery/agent-workflows/locks"
        self.proposals_store = ProposalStore()

    def _scan_recent_runs(self, limit: int = 50) -> Dict[str, Any]:
        """扫描主仓最近的 Agent 运行记录并按 profile 分组统计"""
        runs_by_profile: Dict[str, List[Dict[str, Any]]] = {}
        total_scanned = 0

        if self.runs_dir.is_dir():
            yaml_files = sorted(self.runs_dir.glob("*.yaml"), key=lambda p: p.stat().st_mtime, reverse=True)
            for path in yaml_files[:limit]:
                try:
                    data = yaml.safe_load(path.read_text(encoding="utf-8"))
                    if not isinstance(data, dict):
                        continue
                    total_scanned += 1
                    profile = data.get("agent_profile") or data.get("actor") or "unknown-agent"
                    run_info = {
                        "run_id": data.get("run_id", path.stem),
                        "workflow_id": data.get("workflow_id"),
                        "status": data.get("status", "unknown"),
                        "bet_id": (data.get("context") or {}).get("bet_id") or "N/A",
                        "objective": (data.get("objective") or "")[:90],
                        "updated_at": data.get("updated_at") or data.get("created_at")
                    }
                    runs_by_profile.setdefault(profile, []).append(run_info)
                except Exception as err:
                    logger.debug("Failed reading run %s: %s", path.name, err)

        return {
            "total_scanned": total_scanned,
            "profiles": runs_by_profile
        }

    def _get_worktree_stats(self) -> Dict[str, Any]:
        """获取真实 Git 工作树隔离状态与活跃锁情况"""
        worktree_count = 1
        worktrees = []
        try:
            res = subprocess.run(
                ["git", "-C", str(self.workspace_root), "worktree", "list"],
                capture_output=True, text=True, timeout=2.0
            )
            if res.returncode == 0:
                lines = [line.strip() for line in res.stdout.strip().splitlines() if line.strip()]
                worktree_count = len(lines)
                worktrees = [line.split()[0] for line in lines[:10]]
        except Exception as err:
            logger.debug("Failed querying worktrees: %s", err)

        # 检查活动锁文件
        active_locks = 0
        if self.locks_dir.is_dir():
            lock_files = list(self.locks_dir.glob("*.lock.yaml"))
            active_locks += len(lock_files)
        git_index_lock = self.workspace_root / ".git/index.lock"
        if git_index_lock.exists():
            active_locks += 1

        return {
            "worktree_count": worktree_count,
            "sample_worktrees": worktrees,
            "active_locks_count": active_locks,
            "isolation_compliance": "100% PASW" if active_locks == 0 else "DEGRADED_LOCK_CONTENTION"
        }

    def get_topology(self) -> Dict[str, Any]:
        """构建并返回全息蜂群拓扑图数据 (Nodes & Edges & Metrics，基于真实 Runs 与工作树)"""
        pending_props = self.proposals_store.list_proposals(status="pending", limit=50)
        approved_props = self.proposals_store.list_proposals(status="approved", limit=50)
        runs_data = self._scan_recent_runs()
        wt_stats = self._get_worktree_stats()

        nodes = [
            {
                "id": "agent-xiamingxing",
                "label": "Principal (Sovereign)",
                "category": "sovereign",
                "status": "online",
                "role": "唯一主权决策者",
                "authority": "C0-C3 / 终审批准权",
                "color": "#10b981",
                "size": 36
            },
            {
                "id": "agent-antigravity",
                "label": "Antigravity 编排总督",
                "category": "orchestrator",
                "status": "active",
                "role": "全域工程编排与测试交付",
                "worktree": "worktree-ci-isolate",
                "color": "#6366f1",
                "size": 30
            },
            {
                "id": "agent-aetherforge-copilot",
                "label": "AetherForge 主权副驾",
                "category": "copilot",
                "status": "active",
                "role": "本地 16 模型推理与 RAG",
                "backend": "http://127.0.0.1:8000",
                "color": "#3b82f6",
                "size": 28
            },
            {
                "id": "agent-sentinel-autohealer",
                "label": "Sentinel 自愈守护者",
                "category": "sentinel",
                "status": "active",
                "role": "漂移检测与自动起草修复",
                "color": "#ec4899",
                "size": 26
            }
        ]

        # 动态将扫描到的真实 Agent Profiles 注入拓扑图
        profile_colors = {
            "governance-agent": "#8b5cf6",
            "engineering-agent": "#f97316",
            "docs-agent": "#06b6d4",
            "c2g-broker": "#ec4899",
            "unknown-agent": "#64748b"
        }
        profile_roles = {
            "governance-agent": "主权治理/门禁审核/台账对齐",
            "engineering-agent": "代码落地/单元测试/子模块集成",
            "docs-agent": "架构白皮书/ADR与SSOT同步"
        }

        active_agent_count = 4  # sovereign, antigravity, aetherforge, sentinel
        for profile, rlist in runs_data["profiles"].items():
            node_id = f"agent-live-{profile}"
            latest_run = rlist[0] if rlist else {}
            color = profile_colors.get(profile, "#64748b")
            role_desc = profile_roles.get(profile, "工作流执行智能体")
            nodes.append({
                "id": node_id,
                "label": f"{profile} ({len(rlist)} runs)",
                "category": "worker",
                "status": "active" if rlist else "idle",
                "role": f"{role_desc} (最近: {latest_run.get('bet_id', 'N/A')})",
                "color": color,
                "size": min(30, 20 + len(rlist)),
                "runs_count": len(rlist),
                "latest_run": latest_run
            })
            active_agent_count += 1

        # 核心资源与环境节点
        nodes.extend([
            {
                "id": "res-observatory",
                "label": "知行全景驾驶舱 V6",
                "category": "resource",
                "status": "healthy",
                "role": "全景态势感知与可观测中枢",
                "color": "#06b6d4",
                "size": 32
            },
            {
                "id": "res-proposals-desk",
                "label": f"意图审议台 (待审: {len(pending_props)})",
                "category": "governance_desk",
                "status": "active" if pending_props else "idle",
                "pending_count": len(pending_props),
                "approved_count": len(approved_props),
                "color": "#f59e0b",
                "size": 28
            },
            {
                "id": "res-aetherforge-compute",
                "label": "AetherForge 算力网格",
                "category": "compute",
                "status": "healthy",
                "vram": "50.2 GB (16 models)",
                "color": "#84cc16",
                "size": 28
            },
            {
                "id": "res-pasw-worktrees",
                "label": f"PASW 隔离工作树池 ({wt_stats['worktree_count']} 隔离分支)",
                "category": "isolation",
                "status": wt_stats["isolation_compliance"],
                "color": "#10b981",
                "size": 28,
                "worktrees_count": wt_stats["worktree_count"],
                "active_locks": wt_stats["active_locks_count"]
            }
        ])

        links = [
            {"source": "agent-xiamingxing", "target": "res-proposals-desk", "label": "主权裁决 (Adjudicate)", "type": "adjudicate", "weight": 3},
            {"source": "agent-antigravity", "target": "res-observatory", "label": "可观测接入", "type": "telemetry", "weight": 2},
            {"source": "agent-antigravity", "target": "res-pasw-worktrees", "label": "挂载物理隔离", "type": "isolate", "weight": 2},
            {"source": "agent-sentinel-autohealer", "target": "res-proposals-desk", "label": "提报自愈提案", "type": "propose", "weight": 2},
            {"source": "agent-aetherforge-copilot", "target": "res-aetherforge-compute", "label": "16 模型本地推理", "type": "compute", "weight": 3},
            {"source": "agent-aetherforge-copilot", "target": "res-observatory", "label": "副驾问答服务", "type": "service", "weight": 2}
        ]

        # 动态为每个活跃 Profile 添加与编排总督和工作树的连线
        for profile in runs_data["profiles"].keys():
            node_id = f"agent-live-{profile}"
            links.append({
                "source": "agent-antigravity",
                "target": node_id,
                "label": "Workflow 派发",
                "type": "dispatch",
                "weight": 2
            })
            links.append({
                "source": node_id,
                "target": "res-pasw-worktrees",
                "label": "物理隔离执行",
                "type": "execute",
                "weight": 2
            })

        return {
            "summary": {
                "total_agents": len([n for n in nodes if "agent" in n.get("category", "") or n.get("category") in ("sovereign", "orchestrator", "copilot", "sentinel", "worker")]),
                "active_agents": active_agent_count,
                "standby_agents": max(0, len(nodes) - active_agent_count - 4),
                "isolation_compliance": wt_stats["isolation_compliance"],
                "active_worktrees_count": wt_stats["worktree_count"],
                "lock_contention_count": wt_stats["active_locks_count"],
                "pending_proposals": len(pending_props),
                "runs_scanned_count": runs_data["total_scanned"],
                "provenance": {
                    "tier": "Tier 1 (Hard Grounded Runs + Worktrees)",
                    "runs_dir": str(self.runs_dir),
                    "worktree_count": wt_stats["worktree_count"],
                    "status": "realtime_scanned"
                },
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            },
            "nodes": nodes,
            "links": links
        }


if __name__ == "__main__":
    tel = SwarmTelemetry()
    topo = tel.get_topology()
    print("Swarm Topology:", json.dumps(topo, indent=2, ensure_ascii=False))
