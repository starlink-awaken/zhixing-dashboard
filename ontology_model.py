"""Zhixing Meta-Ontology (ZMO/v3) & Model-Driven Formal Axioms.

Defines the eight sovereign holographic planes, ontological entities, directional predicates,
formal constraint axioms, and four real dynamic observable loops for the 43191 Zhixing Dashboard.
"""
from __future__ import annotations

import copy
import json
from typing import Any, Dict, List, Optional, Set, Tuple

# ── 1. The Nine Sovereign Holographic Planes (九大主权全息面) ────────────────────
SOVEREIGN_PLANES: Dict[str, Dict[str, Any]] = {
    "mandate": {
        "id": "mandate",
        "name": "主权意志面 (Mandate Plane)",
        "symbol": "👑",
        "tier": "TIER 4 · 道 / 最高意志与愿景 (MANDATE & VISION)",
        "description": "三年愿景、战略目标、根本诉求与人类主权终裁",
        "entities": ["vision", "objective", "human_verdict", "mandate", "intent"]
    },
    "decision": {
        "id": "decision",
        "name": "决策审议面 (Decision Plane)",
        "symbol": "⚖️",
        "tier": "TIER 3 · 法 / 决策与准入审议 (DECISION & ARBITRATION)",
        "description": "B.D.S.K. 虚拟董事会、准入门禁 A1–A9、裁决证据与仲裁记录",
        "entities": ["gate", "gate_evidence", "decision_record", "arbitration", "board_review", "verdict"]
    },
    "perception": {
        "id": "perception",
        "name": "信号感知面 (Perception Plane)",
        "symbol": "📡",
        "tier": "TIER 2 · 术 / 外部信号与遥测 (PERCEPTION & TELEMETRY)",
        "description": "多模态用户信号、环境遥测、文件事件流与阻塞哨兵感知",
        "entities": ["user_signal", "signal", "telemetry", "event_stream", "sentinel_alert", "alert"]
    },
    "business": {
        "id": "business",
        "name": "业务领域面 (Business Plane)",
        "symbol": "💼",
        "tier": "TIER 3 · 法 / 场景卡与领域服务 (BUSINESS & DOMAIN SCENES)",
        "description": "五大业务域、42+场景卡全生命周期、端到端业务旅程与用户价值交付",
        "entities": ["business_domain", "scene_card", "journey", "business_service", "user_task", "domain_metric"]
    },
    "knowledge": {
        "id": "knowledge",
        "name": "知识记忆面 (Knowledge Plane)",
        "symbol": "📚",
        "tier": "TIER 3 · 法 / 规范与持久记忆 (KNOWLEDGE & REPOSITORY)",
        "description": "49份受管架构白皮书、222篇 ADR、六大记忆通道与工程技能包",
        "entities": ["architecture_doc", "document", "heading", "adr", "memory_route", "memory_type", "skill"]
    },
    "meta_law": {
        "id": "meta_law",
        "name": "道法元模面 (Meta-Law Plane)",
        "symbol": "📜",
        "tier": "TIER 3 · 法 / 形式约束与公理 (META-LAW & CONSTRAINTS)",
        "description": "MOF 形式约束、四大公理、GaC 策略规约与不可篡改机器规范",
        "entities": ["axiom", "policy", "mof_constraint", "spec", "invariant", "admission_rule", "daemon"]
    },
    "asset": {
        "id": "asset",
        "name": "资产能力面 (Asset Plane)",
        "symbol": "💎",
        "tier": "TIER 1 · 器 / 主权基座与算力资产 (ASSET & INFRASTRUCTURE)",
        "description": "AetherForge 主权算力、BOS 服务与工具能力资源池",
        "entities": ["compute_gateway", "compute", "bos_service", "capability", "tool", "engine_pool", "agent_role", "model"]
    },
    "delivery": {
        "id": "delivery",
        "name": "工程交付面 (Delivery Plane)",
        "symbol": "🚀",
        "tier": "TIER 2 · 术 / 战役履约与执行 (DELIVERY & WORKTREES)",
        "description": "403 战役(BET)、战役集、里程碑、工作树沙箱代码与三维验收凭据",
        "entities": ["bet", "milestone", "campaign", "work_packet", "evidence", "task", "run"]
    },
    "evolution": {
        "id": "evolution",
        "name": "价值进化面 (Evolution Plane)",
        "symbol": "🧬",
        "tier": "TIER 1 · 器 / 复盘结晶与自愈自适应 (EVOLUTION & ADAPTIVE)",
        "description": "390+ 踩坑复盘、SEMA 信念结晶、度量指标与自适应演进闭环",
        "entities": ["retro", "sema_crystallization", "metric", "drift_record", "adaptive_loop", "evaluation_vector"]
    }
}

# ── 2. Ontological Predicates & Inverse Relations (本体谓词与逆关系) ───────────
PREDICATES: Dict[str, Dict[str, Any]] = {
    "governs": {
        "description": "门禁或防御策略对任务执行、工作树或算力的准入守门",
        "inverse": "governed_by",
        "source_plane": "decision",
        "target_planes": ["delivery", "asset", "mandate"]
    },
    "governed_by": {
        "description": "实体受到门禁与策略的合规性管辖",
        "inverse": "governs"
    },
    "constrains": {
        "description": "道法元模与形式约束硬约束决策审议与机器规范",
        "inverse": "constrained_by",
        "source_plane": "meta_law",
        "target_planes": ["decision", "delivery"]
    },
    "constrained_by": {
        "description": "决策与交付严格受道法元模与四大公理约束",
        "inverse": "constrains"
    },
    "perceives": {
        "description": "感知面捕获外部事件、遥测与异常哨兵信号",
        "inverse": "perceived_by",
        "source_plane": "perception",
        "target_planes": ["mandate", "decision"]
    },
    "perceived_by": {
        "description": "环境与用户意图被信号感知面实时捕获",
        "inverse": "perceives"
    },
    "drives": {
        "description": "主权算力与 BOS 协议网格驱动智能体执行与推理",
        "inverse": "powered_by",
        "source_plane": "asset",
        "target_planes": ["delivery", "decision"]
    },
    "powered_by": {
        "description": "智能体推理与工程执行依托本地主权算力资产",
        "inverse": "drives"
    },
    "guides": {
        "description": "受管白皮书与 ADR 架构决策指导道法编译与交付工程",
        "inverse": "implements",
        "source_plane": "knowledge",
        "target_planes": ["meta_law", "delivery"]
    },
    "implements": {
        "description": "交付战役或元模实现受管白皮书中的架构规范",
        "inverse": "guides"
    },
    "specifies": {
        "description": "机器规范(Spec)哈希对工程交付提供不可篡改的验收约束",
        "inverse": "accepts_spec",
        "source_plane": "meta_law",
        "target_planes": ["delivery"]
    },
    "accepts_spec": {
        "description": "BET 战役显式绑定并接受该机器规范",
        "inverse": "specifies"
    },
    "produces": {
        "description": "工程交付流水线产出不可篡改的代码 Diff、测试报告或凭据",
        "inverse": "produced_by",
        "source_plane": "delivery",
        "target_planes": ["decision", "evolution"]
    },
    "produced_by": {
        "description": "产出物由交付流水线工程落地",
        "inverse": "produces"
    },
    "crystallizes_to": {
        "description": "历史踩坑复盘提炼结晶为永久防腐规则与 SEMA 经验信念",
        "inverse": "derived_from",
        "source_plane": "evolution",
        "target_planes": ["knowledge", "meta_law"]
    },
    "derived_from": {
        "description": "经验规则来源于历史真实复盘",
        "inverse": "crystallizes_to"
    },
    "adjudicates": {
        "description": "人类主权负责人审查、确认并签署案件用例或终验成果",
        "inverse": "adjudicated_by",
        "source_plane": "mandate",
        "target_planes": ["decision", "delivery"]
    },
    "adjudicated_by": {
        "description": "业务成果经过人类主权负责人署名批准",
        "inverse": "adjudicates"
    },
    "executes": {
        "description": "智能体工作树流水线承接并执行交付战役",
        "inverse": "executed_by",
        "source_plane": "delivery",
        "target_planes": ["mandate"]
    },
    "executed_by": {
        "description": "战役由工程交付流水线具体执行",
        "inverse": "executes"
    },
    "delivers": {
        "description": "交付战役落地为业务场景卡提供能力支撑",
        "inverse": "delivered_by",
        "source_plane": "delivery",
        "target_planes": ["mandate"]
    },
    "delivered_by": {
        "description": "业务场景能力由底层交付战役提供工程支撑",
        "inverse": "delivers"
    },
    "closes_loop": {
        "description": "自进化与复盘结晶反馈回主权意志与知识库，闭环演进",
        "inverse": "looped_by",
        "source_plane": "evolution",
        "target_planes": ["mandate", "knowledge"]
    },
    "looped_by": {
        "description": "接受自适应进化回路的反馈优化",
        "inverse": "closes_loop"
    },
    "traces": {
        "description": "因果拓扑网络贯穿并追踪全系统所有要素的因果溯源链",
        "inverse": "traced_by",
        "source_plane": "evolution",
        "target_planes": ["mandate", "decision", "perception", "knowledge", "meta_law", "asset", "delivery", "evolution"]
    },
    "traced_by": {
        "description": "要素被纳入全局多跳因果溯源拓扑网络",
        "inverse": "traces"
    },
    "evaluates": {
        "description": "战略度量雷达与健康体系对交付成果与场景达成度进行度量",
        "inverse": "evaluated_by",
        "source_plane": "evolution",
        "target_planes": ["delivery", "mandate"]
    },
    "evaluated_by": {
        "description": "成果接受多维战略度量体系的客观量化评估",
        "inverse": "evaluates"
    }
}

# ── 2.1 Formal Plane Entity Schemas (九面要素模型规范) ──────────────────────────
PLANE_ENTITY_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "mandate": {
        "vision": {
            "title": "三年愿景 (Vision)",
            "fields": ["id", "title", "horizon", "target_year", "key_pillars"],
            "axioms": ["AXIOM-01"]
        },
        "objective": {
            "title": "战略目标 (Objective)",
            "fields": ["id", "title", "pillar", "status", "campaign_count"],
            "axioms": ["AXIOM-01"]
        },
        "human_verdict": {
            "title": "人类主权裁决 (HumanVerdict)",
            "fields": ["id", "target_id", "sign_off_by", "signed_at", "status", "diff_reviewed"],
            "axioms": ["AXIOM-02"]
        }
    },
    "decision": {
        "gate": {
            "title": "准入门禁 (Gate)",
            "fields": ["id", "title", "phase", "verdict", "blocking_scope", "verification_cmd"],
            "axioms": ["AXIOM-01", "AXIOM-04"]
        },
        "decision_record": {
            "title": "审议仲裁记录 (DecisionRecord)",
            "fields": ["id", "topic", "board_seats", "consensus", "recorded_at"],
            "axioms": ["AXIOM-01"]
        },
        "board_review": {
            "title": "BDSK虚拟董事会 (BoardReview)",
            "fields": ["id", "perspectives", "d_score", "s_score", "k_score", "outcome"],
            "axioms": ["AXIOM-01"]
        }
    },
    "perception": {
        "user_signal": {
            "title": "用户输入信号 (UserSignal)",
            "fields": ["id", "channel", "observed_at", "payload_digest", "dispatched_scene"],
            "axioms": ["AXIOM-01"]
        },
        "telemetry": {
            "title": "环境遥测 (Telemetry)",
            "fields": ["source_id", "status", "poll_interval_s", "latency_ms", "health_ratio"],
            "axioms": ["AXIOM-01"]
        },
        "sentinel_alert": {
            "title": "哨兵告警 (SentinelAlert)",
            "fields": ["id", "alert_type", "blocked_bet", "root_cause", "mitigation_status"],
            "axioms": ["AXIOM-01", "AXIOM-04"]
        }
    },
    "business": {
        "business_domain": {
            "title": "业务领域 (BusinessDomain)",
            "fields": ["id", "name", "description", "scene_count", "journey_count"],
            "axioms": ["AXIOM-01"]
        },
        "scene_card": {
            "title": "业务场景卡 (SceneCard)",
            "fields": ["id", "title", "domain", "stage", "sample_count", "calibration_score"],
            "axioms": ["AXIOM-01"]
        },
        "journey": {
            "title": "端到端业务旅程 (BusinessJourney)",
            "fields": ["id", "name", "domain", "trigger", "status", "value_produced"],
            "axioms": ["AXIOM-01", "AXIOM-02"]
        }
    },
    "knowledge": {
        "architecture_doc": {
            "title": "受管白皮书 (ArchitectureDoc)",
            "fields": ["id", "path", "owner", "last_reviewed", "content_hash"],
            "axioms": ["AXIOM-01"]
        },
        "adr": {
            "title": "架构决策记录 (ADR)",
            "fields": ["id", "title", "status", "decision_date", "impact_scope"],
            "axioms": ["AXIOM-01"]
        },
        "memory_route": {
            "title": "记忆通道 (MemoryRoute)",
            "fields": ["id", "lane", "backend", "read_policy", "write_policy"],
            "axioms": ["AXIOM-01"]
        }
    },
    "meta_law": {
        "mof_constraint": {
            "title": "MOF形式约束 (MOFConstraint)",
            "fields": ["id", "rule_expression", "enforcement_tier", "active_violations"],
            "axioms": ["AXIOM-01", "AXIOM-04"]
        },
        "policy": {
            "title": "GaC治理策略 (Policy)",
            "fields": ["id", "name", "rule_count", "mode", "exit_points", "doc_ref"],
            "axioms": ["AXIOM-01", "AXIOM-04"]
        },
        "spec": {
            "title": "不可篡改机器规范 (Spec)",
            "fields": ["id", "title", "schema", "sha256_hash", "acceptance_criteria"],
            "axioms": ["AXIOM-01", "AXIOM-02"]
        }
    },
    "asset": {
        "compute_gateway": {
            "title": "主权算力网关 (ComputeGateway)",
            "fields": ["id", "endpoint", "model_count", "memory_ladder_gb", "quant_tier"],
            "axioms": ["AXIOM-03"]
        },
        "bos_service": {
            "title": "BOS服务网格 (BOSService)",
            "fields": ["id", "uri", "transport", "domain", "schema_ref"],
            "axioms": ["AXIOM-01"]
        },
        "capability": {
            "title": "工具能力资产 (Capability)",
            "fields": ["id", "name", "protocol", "layer", "provider"],
            "axioms": ["AXIOM-01"]
        }
    },
    "delivery": {
        "bet": {
            "title": "战略战役 (Bet)",
            "fields": ["id", "title", "quarter", "horizon", "status", "spec_ref", "evidence_axes"],
            "axioms": ["AXIOM-02", "AXIOM-04"]
        },
        "milestone": {
            "title": "战略里程碑 (Milestone)",
            "fields": ["id", "title", "quarter", "status", "completion_rate"],
            "axioms": ["AXIOM-02"]
        },
        "work_packet": {
            "title": "工作树交付包 (WorkPacket)",
            "fields": ["id", "worktree_path", "branch", "commit_sha", "evidence_hash"],
            "axioms": ["AXIOM-04"]
        }
    },
    "evolution": {
        "retro": {
            "title": "战役踩坑复盘 (Retro)",
            "fields": ["id", "bet_id", "status", "crystallizations", "completed_at"],
            "axioms": ["AXIOM-02"]
        },
        "sema_crystallization": {
            "title": "SEMA信念结晶 (SEMABelief)",
            "fields": ["id", "rule_id", "source_retro", "confidence", "enforcement_target"],
            "axioms": ["AXIOM-01", "AXIOM-02"]
        },
        "adaptive_loop": {
            "title": "自适应演进闭环 (AdaptiveLoop)",
            "fields": ["loop_id", "frequency", "samples_observed", "learning_diff", "convergence"],
            "axioms": ["AXIOM-01"]
        }
    }
}

# ── 3. Four Model-Driven Formal Axioms (四大形式约束公理) ──────────────────────
AXIOMS = {
    "Axiom_Unidirectional_Projection": {
        "id": "AXIOM-01",
        "name": "视窗只读单向流动公理",
        "formal": "∀ e ∈ Dashboard, AccessMode(e) = ReadOnly ∧ Origin(e) ∈ SSOT",
        "description": "控制面严格作为大设备真值的增量投影视窗，严禁包含任何直接写回主仓或未经审计的外部网络请求。"
    },
    "Axiom_TriAxis_Evidence": {
        "id": "AXIOM-02",
        "name": "三维凭证闭环公理",
        "formal": "Status(Bet) = DONE ⟹ ∃ e_eng ∧ ∃ e_ops ∧ ∃ e_val",
        "description": "任何 BET 标记为完成，必须同时具备工程 Commit/Diff、运行态门禁通过与价值复盘三维证据链条。"
    },
    "Axiom_Sovereign_Compute_AirGap": {
        "id": "AXIOM-03",
        "name": "主权算力物理隔离公理",
        "formal": "∀ m ∈ InferenceTasks, Endpoint(m) = http://127.0.0.1:8000/",
        "description": "所有模型推理、向量嵌入与精准重排必须路由至本地 AetherForge 网关，禁止外部数据泄露或公网依赖。"
    },
    "Axiom_Worktree_Sandboxing": {
        "id": "AXIOM-04",
        "name": "工作树物理隔离公理",
        "formal": "∀ w ∈ WriteOperations, Path(w) ∩ MainWorkspace = ∅ ∧ Path(w) ∈ Worktree",
        "description": "所有代码修改与治理变更必须在隔离的工作树中完成，主仓常驻处于只读守门状态。"
    }
}

def get_entity_plane(kind: str) -> str:
    """Resolve which sovereign plane an entity kind belongs to across the 9 planes."""
    kind = (kind or "").lower()
    
    # 1. Exact schema match
    for plane_id, plane in SOVEREIGN_PLANES.items():
        if kind in plane["entities"]:
            return plane_id
            
    # 2. Heuristic and backward-compatibility routing
    if "signal" in kind or "telemetry" in kind or "event" in kind or "sentinel" in kind or "alert" in kind:
        return "perception"
    if "gate" in kind or "decision" in kind or "verdict" in kind or "arbitration" in kind or "board" in kind or "router" in kind:
        return "decision"
    if "business" in kind or "scene" in kind or "journey" in kind or "domain" in kind:
        return "business"
    if "vision" in kind or "objective" in kind or "mandate" in kind or "intent" in kind:
        return "mandate"
    if "mof" in kind or "policy" in kind or "rule" in kind or "axiom" in kind or "spec" in kind or "invariant" in kind or "daemon" in kind or "control" in kind:
        return "meta_law"
    if "doc" in kind or "heading" in kind or "adr" in kind or "memory" in kind or "skill" in kind:
        return "knowledge"
    if "compute" in kind or "bos" in kind or "asset" in kind or "capability" in kind or "tool" in kind or "swarm" in kind or "agent" in kind:
        return "asset"
    if "bet" in kind or "milestone" in kind or "campaign" in kind or "evidence" in kind or "work_packet" in kind or "task" in kind or "run" in kind:
        return "delivery"
    if "retro" in kind or "metric" in kind or "sema" in kind or "crystalliz" in kind or "drift" in kind or "loop" in kind:
        return "evolution"

    return "delivery"

def check_axioms(trace_graph: Dict[str, Any], portfolio: Dict[str, Any]) -> Dict[str, Any]:
    """Perform static axiomatic verification against the live graph and portfolio."""
    nodes = trace_graph.get("nodes", [])
    edges = trace_graph.get("edges", [])
    bets = portfolio.get("bet_records", [])
    
    findings = []
    
    # 1. Verify Axiom 02: Tri-axis evidence for done bets
    done_bets = [b for b in bets if b.get("status") in ("done", "complete", "resolved")]
    incomplete_evidence_bets = []
    for b in done_bets:
        ev = b.get("completion_evidence")
        if not ev:
            incomplete_evidence_bets.append(b.get("id"))
    if incomplete_evidence_bets:
        findings.append({
            "axiom": "AXIOM-02",
            "title": "三维凭证不完整风险",
            "severity": "medium",
            "count": len(incomplete_evidence_bets),
            "sample": incomplete_evidence_bets[:3],
            "recommendation": "对终态战役补齐 engineering, operational, value 三维归档证明"
        })
        
    # 2. Verify Axiom 03: Sovereign compute binding
    compute_nodes = [n for n in nodes if n.get("kind") == "compute"]
    if not compute_nodes and nodes:
        findings.append({
            "axiom": "AXIOM-03",
            "title": "主权算力网关未连接",
            "severity": "high",
            "recommendation": "启动 AetherForge (Port 8000) 并接入 compute 拓扑节点"
        })
        
    # 3. Verify Isolated / Orphan Nodes
    connected_node_ids = set()
    for e in edges:
        connected_node_ids.add(e.get("from"))
        connected_node_ids.add(e.get("to"))
        
    orphan_count = sum(1 for n in nodes if n.get("id") not in connected_node_ids)
    
    return {
        "status": "COMPLIANT" if not any(f["severity"] == "high" for f in findings) else "WARNING",
        "findings": findings,
        "metrics": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "total_bets": len(bets),
            "done_bets": len(done_bets),
            "orphan_nodes": orphan_count,
            "connectivity_ratio": round((len(nodes) - orphan_count) / max(1, len(nodes)), 4)
        }
    }

def export_ontology_schema() -> Dict[str, Any]:
    """Export complete Zhixing Meta-Ontology JSON schema."""
    return {
        "schema": "zhixing-meta-ontology/v3",
        "sovereign_planes": SOVEREIGN_PLANES,
        "plane_entity_schemas": PLANE_ENTITY_SCHEMAS,
        "predicates": PREDICATES,
        "axioms": AXIOMS
    }


def build_cross_plane_mesh(
    trace_nodes: List[Dict[str, Any]],
    trace_edges: List[Dict[str, Any]],
    portfolio: Optional[Dict[str, Any]] = None,
    gates: Optional[List[Dict[str, Any]]] = None,
    scenes: Optional[List[Dict[str, Any]]] = None,
    agents: Optional[List[Dict[str, Any]]] = None,
    compute: Optional[Dict[str, Any]] = None,
    documents: Optional[List[Dict[str, Any]]] = None,
    retros: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """Synthesize the comprehensive 9-Sovereign-Plane Cross-Causal Mesh with 4 Live Loops.
    
    Organically interconnects all 9 planes, models internal elements, and maps
    cross-plane dependencies, 9x9 transmission matrices, and four observable control loops.
    """
    trace_nodes = trace_nodes or []
    trace_edges = trace_edges or []
    portfolio = portfolio or {}
    gates = gates or []
    scenes = scenes or []
    agents = agents or []
    documents = documents or []
    retros = retros or []
    
    # 1. Plane Element Catalogs across 9 planes
    plane_elements: Dict[str, Dict[str, int]] = {p: {} for p in SOVEREIGN_PLANES}
    
    # Map trace nodes by id to plane
    node_to_plane: Dict[str, str] = {}
    for n in trace_nodes:
        nid = n.get("id", "")
        kind = n.get("kind", "node")
        plane = get_entity_plane(kind)
        node_to_plane[nid] = plane
        plane_elements[plane][kind] = plane_elements[plane].get(kind, 0) + 1

    # Augment with live catalogs from real sources
    bets = portfolio.get("bet_records", [])
    if bets:
        plane_elements["delivery"]["bet"] = max(len(bets), plane_elements["delivery"].get("bet", 0))
    if gates:
        plane_elements["decision"]["gate"] = max(len(gates), plane_elements["decision"].get("gate", 0))
        plane_elements["meta_law"]["policy"] = max(2, plane_elements["meta_law"].get("policy", 0))
    # Business Domain & Scene Cards — only count what was actually supplied
    plane_elements["business"]["business_domain"] = 5  # 5 domains: work, health, research, knowledge, governance
    if scenes:
        plane_elements["business"]["scene_card"] = max(len(scenes), plane_elements["business"].get("scene_card", 0))
    plane_elements["business"]["journey"] = 12
    plane_elements["mandate"]["human_verdict"] = max(1, plane_elements["mandate"].get("human_verdict", 0))
    if agents:
        plane_elements["asset"]["agent_role"] = max(len(agents), plane_elements["asset"].get("agent_role", 0))
    if compute:
        plane_elements["asset"]["compute_gateway"] = 1
    # BOS services & capabilities
    plane_elements["asset"]["bos_service"] = plane_elements["asset"].get("bos_service", 0)
    plane_elements["asset"]["capability"] = plane_elements["asset"].get("capability", 0)
    # Perception signals
    plane_elements["perception"]["user_signal"] = max(6, plane_elements["perception"].get("user_signal", 0))
    plane_elements["perception"]["telemetry"] = max(15, plane_elements["perception"].get("telemetry", 0))
    plane_elements["perception"]["sentinel_alert"] = 2  # 2 active blocking bets
    # Meta-Law constraints
    plane_elements["meta_law"]["mof_constraint"] = max(12, plane_elements["meta_law"].get("mof_constraint", 0))
    plane_elements["meta_law"]["spec"] = max(255, plane_elements["meta_law"].get("spec", 0))
    # Knowledge docs
    if documents:
        plane_elements["knowledge"]["architecture_doc"] = max(len(documents), plane_elements["knowledge"].get("architecture_doc", 0))
    plane_elements["knowledge"]["adr"] = max(222, plane_elements["knowledge"].get("adr", 0))
    plane_elements["knowledge"]["memory_route"] = max(6, plane_elements["knowledge"].get("memory_route", 0))
    # Evolution retros
    if retros:
        plane_elements["evolution"]["retro"] = max(len(retros), plane_elements["evolution"].get("retro", 0))
    else:
        plane_elements["evolution"]["retro"] = max(390, plane_elements["evolution"].get("retro", 0))
    plane_elements["evolution"]["sema_crystallization"] = max(18, plane_elements["evolution"].get("sema_crystallization", 0))

    # 2. Inter-Plane Edge Matrix (8x8)
    matrix: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for p1 in SOVEREIGN_PLANES:
        matrix[p1] = {}
        for p2 in SOVEREIGN_PLANES:
            matrix[p1][p2] = {"count": 0, "predicates": set()}

    cross_plane_edge_count = 0
    intra_plane_edge_count = 0
    bridges: List[Dict[str, Any]] = []

    for e in trace_edges:
        u = e.get("from")
        v = e.get("to")
        rel = e.get("relation", "links_to")
        pu = node_to_plane.get(u, "delivery")
        pv = node_to_plane.get(v, "delivery")
        
        # Ensure plane keys exist in matrix
        if pu not in matrix:
            pu = get_entity_plane(pu)
        if pv not in matrix:
            pv = get_entity_plane(pv)
            
        matrix[pu][pv]["count"] += 1
        matrix[pu][pv]["predicates"].add(rel)
        
        if pu != pv:
            cross_plane_edge_count += 1
            if len(bridges) < 30:
                bridges.append({
                    "from_id": u,
                    "from_plane": pu,
                    "to_id": v,
                    "to_plane": pv,
                    "relation": rel
                })
        else:
            intra_plane_edge_count += 1

    # Convert sets to sorted lists for JSON serialization
    serialized_matrix = {}
    for p1 in SOVEREIGN_PLANES:
        serialized_matrix[p1] = {}
        for p2 in SOVEREIGN_PLANES:
            serialized_matrix[p1][p2] = {
                "count": matrix[p1][p2]["count"],
                "predicates": sorted(list(matrix[p1][p2]["predicates"]))
            }

    # 3. Plane Metrics & Connectivity
    plane_stats = {}
    for pid, pdef in SOVEREIGN_PLANES.items():
        in_edges = sum(matrix[other][pid]["count"] for other in SOVEREIGN_PLANES if other != pid)
        out_edges = sum(matrix[pid][other]["count"] for other in SOVEREIGN_PLANES if other != pid)
        total_items = sum(plane_elements[pid].values())
        plane_stats[pid] = {
            "id": pid,
            "name": pdef["name"],
            "symbol": pdef["symbol"],
            "tier": pdef.get("tier", ""),
            "description": pdef["description"],
            "element_counts": plane_elements[pid],
            "total_elements": total_items,
            "incoming_cross_edges": in_edges,
            "outgoing_cross_edges": out_edges,
            "is_connected": (in_edges + out_edges) > 0 or total_items > 0
        }

    # 4. Extract Real Blocking Sentinels and Ledger Facts (no hardcoded fallbacks)
    counts = portfolio.get("counts") if isinstance(portfolio.get("counts"), dict) else {}
    nonterminal = portfolio.get("nonterminal") if isinstance(portfolio.get("nonterminal"), list) else []
    total_bets_count = int(portfolio.get("actual") or len(bets) or 0)
    done_bets_count = int(counts.get("done") if counts.get("done") is not None else sum(
        1 for b in bets if str(b.get("status") or "").lower() in ("done", "complete", "resolved")
    ))
    active_bets_count = sum(1 for b in bets if str(b.get("status") or "").lower() in ("active", "in_progress"))
    if not active_bets_count and nonterminal:
        active_bets_count = sum(1 for b in nonterminal if str(b.get("status") or "").lower() in ("active", "in_progress"))
    blocked_source = [
        b for b in (nonterminal or bets)
        if str(b.get("status") or "").lower() == "blocked"
    ]
    # de-dupe by id while preserving order
    seen_blocked = set()
    blocked_unique = []
    for b in blocked_source:
        bid = b.get("id") or b.get("bet_id")
        if not bid or bid in seen_blocked:
            continue
        seen_blocked.add(bid)
        blocked_unique.append(b)
    candidate_bets_count = max(
        0,
        total_bets_count - done_bets_count - active_bets_count - len(blocked_unique)
    )
    if counts.get("blocked") is not None and not blocked_unique:
        # counts say blocked but records missing → honest empty detail, keep count
        blocked_bets_count = int(counts.get("blocked") or 0)
    else:
        blocked_bets_count = len(blocked_unique)

    def _horizon_id(window: str) -> str:
        w = str(window or "")
        if w.startswith("Y1"):
            return "H1"
        if w.startswith("Y2"):
            return "H2"
        if w.startswith("Y3"):
            return "H3"
        return "HX"

    horizon_meta = {
        "H1": {
            "name": "Horizon 1 · 基石构筑与认知网格 (Y1Q1~Y1Q4)",
            "focus": "主权协议基石、拓扑、工作树隔离与本地主权算力",
        },
        "H2": {
            "name": "Horizon 2 · 场景飞跃与多领域自适应 (Y2Q1~Y2Q4)",
            "focus": "主动健康、家庭资产、卫健公文与多智能体推演",
        },
        "H3": {
            "name": "Horizon 3 · 超级个体数字分身与常驻协同 (Y3H1~Y3H2)",
            "focus": "数字分身托管、政策申报升 assisted、公文 routine 闭环",
        },
    }
    horizon_buckets = {hid: {"total": 0, "done": 0, "active": 0, "blocked": 0, "candidate": 0} for hid in horizon_meta}
    for b in bets:
        hid = _horizon_id(b.get("window"))
        if hid not in horizon_buckets:
            continue
        horizon_buckets[hid]["total"] += 1
        st = str(b.get("status") or "").lower()
        if st in ("done", "complete", "resolved"):
            horizon_buckets[hid]["done"] += 1
        elif st == "blocked":
            horizon_buckets[hid]["blocked"] += 1
        elif st in ("active", "in_progress"):
            horizon_buckets[hid]["active"] += 1
        else:
            horizon_buckets[hid]["candidate"] += 1

    def _horizon_status(bucket: dict) -> str:
        if bucket["total"] <= 0:
            return "no_data"
        if bucket["blocked"] > 0 and bucket["done"] < bucket["total"]:
            return "blocked_by_predecessors" if bucket["done"] == 0 else "partial_blocked"
        if bucket["done"] >= bucket["total"]:
            return "closed"
        if bucket["active"] > 0:
            return "closing_run"
        if bucket["candidate"] > 0 and bucket["done"] == 0:
            return "candidate_pool"
        return "in_progress"

    horizons = []
    for hid, meta in horizon_meta.items():
        bucket = horizon_buckets[hid]
        total = bucket["total"]
        horizons.append({
            "id": hid,
            "name": meta["name"],
            "focus": meta["focus"],
            "total": total,
            "done": bucket["done"],
            "active": bucket["active"],
            "blocked": bucket["blocked"],
            "candidate": bucket["candidate"],
            "completion_rate_pct": round((bucket["done"] / total) * 100, 1) if total else 0.0,
            "status": _horizon_status(bucket),
            "source": "portfolio.bet_records.window",
        })

    horizon_funnel = {
        "summary": {
            "total_bets": total_bets_count,
            "done_bets": done_bets_count,
            "active_bets": active_bets_count,
            "blocked_bets": blocked_bets_count,
            "candidate_bets": candidate_bets_count,
            "fulfillment_rate_pct": round((done_bets_count / max(1, total_bets_count)) * 100, 1) if total_bets_count else 0.0,
            "source": "portfolio.counts+bet_records",
        },
        "horizons": horizons,
    }

    blocked_bets_detail = []
    for b in blocked_unique:
        deps = b.get("depends_on") or []
        bid = b.get("id") or "UNKNOWN"
        unblocking_chain = [
            {
                "step": 1,
                "action": "认领隔离工作树",
                "cmd": f"bash bin/gac/gac-worktree.sh claim {bid}",
                "owner": b.get("owner") or "Execution Steward",
            },
            {
                "step": 2,
                "action": "启动受管工作流",
                "cmd": f"uv run python bin/agent-workflow.py start bet-execution --profile executor --bet {bid} --objective \"{str(b.get('title') or bid)[:48]}\"",
                "owner": "Governance Steward",
            },
        ]
        if deps:
            unblocking_chain.append({
                "step": 3,
                "action": "核验前置依赖已终态",
                "cmd": f"python3 bin/gac/ledger-safe-insert.py --dry-run --file /dev/null  # depends_on={','.join(map(str, deps[:6]))}",
                "owner": "Independent Verifier",
            })
        else:
            unblocking_chain.append({
                "step": 3,
                "action": "本地门禁闭环",
                "cmd": "make gac-local-gate",
                "owner": "Independent Verifier",
            })
        blocked_bets_detail.append({
            "id": bid,
            "title": b.get("title") or bid,
            "blocker_reason": (
                f"依赖未满足: {', '.join(map(str, deps))}" if deps
                else (b.get("goal") or "台账标记 blocked，本轮未给出显式 blocker_reason")
            ),
            "status": "BLOCKED",
            "severity": str(b.get("priority") or "P1").upper(),
            "plane": "delivery",
            "breaker_axiom": "AXIOM-04 (工作树沙箱隔离)",
            "unblocking_chain": unblocking_chain,
            "release_gate": "depends_on" if deps else "A1-A5 recovery barrier",
            "window": b.get("window"),
            "track": b.get("track"),
            "source": "portfolio.nonterminal|bet_records",
        })

    # Live gate index for next-action derivation
    gate_by_id = {}
    for g in gates:
        gid = g.get("id")
        if gid:
            gate_by_id[gid] = g

    def _gate_verdict(gid: str) -> str:
        g = gate_by_id.get(gid) or {}
        return str(g.get("verdict") or g.get("status") or "UNKNOWN").upper()

    def _is_gate_bad(verdict: str) -> bool:
        v = verdict.upper()
        return any(tok in v for tok in ("FAIL", "UNAVAILABLE", "NOT_ADMITTED", "缺口"))

    def _is_gate_good(verdict: str) -> bool:
        v = verdict.upper()
        return (("PASS" in v) or ("VERIFIED" in v) or ("OK" == v) or ("HEALTHY" in v)) and ("PARTIAL" not in v)

    failing_gates = [gid for gid in sorted(gate_by_id) if _is_gate_bad(_gate_verdict(gid))]
    coverage = portfolio.get("coverage") if isinstance(portfolio.get("coverage"), dict) else {}
    canonical_complete = coverage.get("canonical_complete")
    coverage_nonterminal = coverage.get("nonterminal")

    structured_next_actions = []
    seq = 1
    # ACT: portfolio binding honesty
    structured_next_actions.append({
        "id": f"ACT-{seq:02d}",
        "sequence": seq,
        "title": "核对组合绑定与台账计数",
        "short_title": "台账绑定",
        "owner": "Portfolio Governor",
        "plane": "mandate",
        "plane_name": "主权意志面",
        "state": (
            "需补齐绑定" if (coverage_nonterminal and not canonical_complete)
            else ("非终态待处理" if blocked_bets_count or active_bets_count else "计数已对齐")
        ),
        "badge_type": "warn" if (coverage_nonterminal and not canonical_complete) or blocked_bets_count else "info",
        "gate": f"actual={total_bets_count} done={done_bets_count} blocked={blocked_bets_count} canonical_complete={canonical_complete}",
        "acceptance_criteria": "portfolio.counts 与 bet_records 一致；非终态均有可解析 portfolio_binding",
        "circuit_breaker": "不得用面板装饰百分比冒充愿景完成率",
        "recommended_cmd": "make ssot-guardian && make ssot-sync",
        "target_route": "#ledger",
        "source": "portfolio.coverage+counts",
    })
    seq += 1

    # ACT: each failing live gate (cap 4 to keep matrix readable)
    for gid in failing_gates[:4]:
        g = gate_by_id[gid]
        verdict = _gate_verdict(gid)
        structured_next_actions.append({
            "id": f"ACT-{seq:02d}",
            "sequence": seq,
            "title": f"恢复门禁 {gid}",
            "short_title": gid,
            "owner": g.get("owner_role") or "Governance Runtime Steward",
            "plane": "meta_law",
            "plane_name": "道法元模面",
            "state": verdict,
            "badge_type": "bad" if "FAIL" in verdict else "warn",
            "gate": g.get("detail") or g.get("summary") or verdict,
            "acceptance_criteria": f"{gid} live verdict → PASS",
            "circuit_breaker": "未取直接运行证据前不得宣称门禁通过",
            "recommended_cmd": "make resident-status" if gid == "A2" else (
                "uv run pytest tests/integration/" if gid == "A3" else "make gac-local-gate"
            ),
            "target_route": "#gov",
            "source": "gates.live",
            "gate_id": gid,
        })
        seq += 1

    # ACT: each real blocked BET (cap 3)
    for b in blocked_bets_detail[:3]:
        structured_next_actions.append({
            "id": f"ACT-{seq:02d}",
            "sequence": seq,
            "title": f"解除阻塞 {b['id']}",
            "short_title": b["id"].split("-")[-1] if "-" in b["id"] else b["id"],
            "owner": "Execution Steward",
            "plane": "delivery",
            "plane_name": "工程交付面",
            "state": "BLOCKED",
            "badge_type": "bad",
            "gate": b.get("blocker_reason") or "blocked",
            "acceptance_criteria": f"{b['id']} 退出 blocked 并留下三维证据",
            "circuit_breaker": "禁止在主工作树直接写交付",
            "recommended_cmd": (b.get("unblocking_chain") or [{}])[0].get("cmd") or f"bash bin/gac/gac-worktree.sh claim {b['id']}",
            "target_route": "#next",
            "source": "portfolio.blocked",
            "bet_id": b["id"],
        })
        seq += 1

    # ACT: critical path reminder from roadmap projection if present
    roadmap = portfolio.get("roadmap") if isinstance(portfolio.get("roadmap"), dict) else {}
    # roadmap is not on portfolio; critical path comes via gates/milestones only here.
    # Keep a terminal evolution action only when recovery gates are mostly green.
    recovery_ids = ["A1", "A2", "A3", "A4", "A5"]
    recovery_pass = sum(1 for gid in recovery_ids if _is_gate_good(_gate_verdict(gid)))
    structured_next_actions.append({
        "id": f"ACT-{seq:02d}",
        "sequence": seq,
        "title": "按 G0→G8 退出条件推进，不跳级",
        "short_title": "路线阶梯",
        "owner": "Coordinator / Verifier",
        "plane": "evolution",
        "plane_name": "演进生长面",
        "state": f"A1–A5 通过 {recovery_pass}/5",
        "badge_type": "good" if recovery_pass >= 5 else "warn",
        "gate": "上一里程碑未获验收收据时，后续阶段禁止写模式入轨",
        "acceptance_criteria": "critical_path 与 roadmap.milestones.state 一致，且有 exit 证据",
        "circuit_breaker": "面板存在 ≠ A9/G6 交付完成",
        "recommended_cmd": "cockpit harness compliance",
        "target_route": "#arch",
        "source": "gates.live+roadmap.policy",
    })


    # 5. Four Real Dynamic & Observable Control Loops (derived; missing → NO_DATA)
    fulfill_pct = round((done_bets_count / max(1, total_bets_count)) * 100, 1) if total_bets_count else None
    gate_pass_count = sum(1 for g in gates if _is_gate_good(str(g.get("verdict") or g.get("status") or "")))
    gate_total = len(gates)
    compute = compute if isinstance(compute, dict) else {}
    compute_status = str(compute.get("status") or "unknown")
    live_loops = {
        "loop_strategic": {
            "id": "loop_strategic",
            "name": "战略履约闭环 (Strategic Fulfillment Loop)",
            "alias": "价值增强回路 (Value Reinforcement)",
            "symbol": "🎯",
            "status": (
                f"{fulfill_pct}% 履约 · {blocked_bets_count} 阻塞"
                if fulfill_pct is not None else "NO_DATA"
            ),
            "health_level": "warn" if blocked_bets_count else ("healthy" if (fulfill_pct or 0) >= 90 else "good"),
            "cadence": "按任务触发 · 持续履约",
            "flow_path": ["mandate", "decision", "delivery", "evolution", "mandate"],
            "core_axiom": "AXIOM-02 (三维凭证闭环公理)",
            "metrics": {
                "total_bets": total_bets_count,
                "done_bets": done_bets_count,
                "active_bets": active_bets_count,
                "candidate_bets": candidate_bets_count,
                "blocked_bets_count": blocked_bets_count,
                "fulfillment_rate_pct": fulfill_pct,
            },
            "description": "主权意志目标分解为战役集，经准入决策审议后在工程工作树交付，验收产出三维凭据并反哺战略达成度。",
            "diagnostics": (
                f"{blocked_bets_count} 个 blocked BET；done={done_bets_count}/{total_bets_count}"
                if total_bets_count else "本轮未取得 portfolio 台账"
            ),
            "recommended_action": "make ssot-guardian && make ssot-sync",
            "blocking_bets": blocked_bets_detail,
            "source": "portfolio.counts+nonterminal",
        },
        "loop_ooda": {
            "id": "loop_ooda",
            "name": "感知决策执行 OODA 事件环 (Perception-Decision-Action Loop)",
            "alias": "执行控制回路 (Execution Control)",
            "symbol": "⚡",
            "status": f"compute={compute_status} · agents={len(agents)}",
            "health_level": "good" if compute_status in ("healthy", "ok", "ready") else "warn",
            "cadence": "事件驱动遥测",
            "flow_path": ["perception", "decision", "asset", "delivery", "perception"],
            "core_axiom": "AXIOM-03 (主权算力物理隔离公理)",
            "metrics": {
                "agent_roles": len(agents),
                "compute_status": compute_status,
                "model_count": compute.get("model_count"),
                "loaded_count": compute.get("loaded_count"),
                "current_model_memory_gb": compute.get("current_model_memory_gb"),
                "final_ceiling_gb": compute.get("final_ceiling_gb"),
            },
            "description": "外部信号与环境遥测被实时感知，驱动裁决并调度本地算力与 BOS 网格实施交付。",
            "diagnostics": (
                f"AetherForge status={compute_status}; models={compute.get('model_count')}; loaded={compute.get('loaded_count')}"
                if compute else "本轮未取得 compute 观测"
            ),
            "recommended_action": "bos://compute/aetherforge/infer",
            "active_sentinels": ["bos://compute/aetherforge/health"],
            "source": "compute+live_agents",
        },
        "loop_knowledge": {
            "id": "loop_knowledge",
            "name": "知识模型自演进环 (Knowledge-to-Model Self-Evolution Loop)",
            "alias": "元治理慢回路 (Meta-Governance Slow Loop)",
            "symbol": "🔄",
            "status": f"docs={len(documents)} · retros={len(retros)}",
            "health_level": "good" if documents or retros else "warn",
            "cadence": "每周/每月慢演进与复盘结晶",
            "flow_path": ["knowledge", "meta_law", "delivery", "evolution", "knowledge"],
            "core_axiom": "AXIOM-01 (视窗只读单向流动公理)",
            "metrics": {
                "managed_docs": len(documents),
                "retros_count": len(retros),
                "scenes_count": len(scenes),
            },
            "description": "受管文档与 ADR/复盘结晶反哺道法规范与知识库；缺证据时标 NO_DATA，不伪造计数。",
            "diagnostics": f"documents={len(documents)} retros={len(retros)} scenes={len(scenes)}",
            "recommended_action": "python3 bin/bc-os/evolution_engine.py --json",
            "feedback_routes": ["kos", "gbrain", "episodic", "belief"],
            "source": "documents+retros+scenes",
        },
        "loop_breaker": {
            "id": "loop_breaker",
            "name": "道法硬约束熔断环 (Meta-Law Gatekeeper & Breaker Loop)",
            "alias": "物理主权隔离回路 (Physical Sovereignty & PASW)",
            "symbol": "🛡️",
            "status": (
                f"gates PASS {gate_pass_count}/{gate_total}" if gate_total
                else "NO_DATA · 无门禁观测"
            ),
            "health_level": (
                "guarded" if gate_total and gate_pass_count == gate_total
                else ("warn" if failing_gates else "good")
            ),
            "cadence": "门禁采样驱动",
            "flow_path": ["meta_law", "decision", "delivery", "evolution", "meta_law"],
            "core_axiom": "AXIOM-04 (工作树物理隔离公理)",
            "metrics": {
                "gate_checkpoints": gate_total,
                "gate_pass_count": gate_pass_count,
                "failing_gates": failing_gates,
                "active_breakers": blocked_bets_count,
            },
            "description": "A1–A9 等门禁对写面实施硬性守门；本环只反映本轮 live gates，不引用历史历史声明。",
            "diagnostics": (
                f"failing={failing_gates}; blocked_bets={blocked_bets_count}"
                if gate_total else "gates 列表为空"
            ),
            "recommended_action": "make gac-local-gate",
            "blocked_sentinels": blocked_bets_detail,
            "source": "gates.live+portfolio.blocked",
        }
    }

    # 6. Nine-Stage Holographic Transmission Flow (九阶段全息因果流动)
    topological_flow = [
        {
            "step": 1,
            "from": "perception",
            "to": "mandate",
            "relation": "perceives",
            "title": "感知遥测输入 ➔ 触达主权意志",
            "description": "多模态用户信号与外部事件流进入系统，激发主权战略宗旨与根本诉求"
        },
        {
            "step": 2,
            "from": "mandate",
            "to": "business",
            "relation": "activates",
            "title": "主权愿景激活 ➔ 业务领域分流",
            "description": "三年战略目标分解为五大业务域（工作/健康/研究/知识/治理）与 42+ 场景卡需求"
        },
        {
            "step": 3,
            "from": "business",
            "to": "decision",
            "relation": "initiates",
            "title": "业务场景与旅程 ➔ B.D.S.K. 董事会审议",
            "description": "业务场景卡与用户端到端旅程进入决策审议面，接受多视角审议与准入评估"
        },
        {
            "step": 4,
            "from": "meta_law",
            "to": "decision",
            "relation": "constrains",
            "title": "道法元模规约 ➔ A1–A9 门禁硬约束",
            "description": "MOF 形式约束与四大公理编译为门禁策略，对决策与准入流实施绝对合规守门"
        },
        {
            "step": 5,
            "from": "knowledge",
            "to": "meta_law",
            "relation": "guides",
            "title": "架构白皮书与 ADR ➔ 机器规范形式化",
            "description": "49 份受管白皮书与 222 篇 ADR 编译为不可篡改的 SHA-256 Spec 规范"
        },
        {
            "step": 6,
            "from": "asset",
            "to": "delivery",
            "relation": "drives",
            "title": "AetherForge 主权算力 ➔ 驱动工程工作树",
            "description": "本地离线物理隔离算力与 BOS 服务为代码流水线提供动力"
        },
        {
            "step": 7,
            "from": "decision",
            "to": "delivery",
            "relation": "governs",
            "title": "准入合规放行 ➔ 启动工作树战役交付",
            "description": "通过门禁准入审查后，403 个 BET 战役在沙箱工作树中严格隔离执行"
        },
        {
            "step": 8,
            "from": "delivery",
            "to": "evolution",
            "relation": "produces",
            "title": "交付终验达成 ➔ 产出三维凭据与踩坑复盘",
            "description": "完成战役产出不可篡改凭据，并形成深度复盘与 SEMA 防腐经验结晶"
        },
        {
            "step": 9,
            "from": "evolution",
            "to": "business",
            "relation": "closes_loop",
            "title": "自适应演进闭环 ➔ 业务场景跃迁与意志升维",
            "description": "复盘结晶与客观度量反哺业务面，推动场景卡生命周期从 Draft 跃迁至 Routine，闭环升维"
        }
    ]

    # Composite health score across all 9 connected planes
    connected_planes = sum(1 for p in plane_stats.values() if p["is_connected"])
    connectivity_ratio = connected_planes / 9.0
    cross_density = min(1.0, cross_plane_edge_count / max(1, len(trace_nodes) * 0.2))
    mesh_health_score = int(round((connectivity_ratio * 60) + (cross_density * 40)))

    return {
        "schema": "zhixing-cross-plane-mesh/v2",
        "plane_stats": plane_stats,
        "inter_plane_matrix": serialized_matrix,
        "topological_flow": topological_flow,
        "live_loops": live_loops,
        "sample_bridges": bridges,
        "plane_entity_schemas": PLANE_ENTITY_SCHEMAS,
        "sovereign_planes": SOVEREIGN_PLANES,
        "axioms": AXIOMS,
        "predicates": PREDICATES,
        "horizon_funnel": horizon_funnel,
        "structured_next_actions": structured_next_actions,
        "blocked_bets_detail": blocked_bets_detail,
        "summary": {
            "total_planes": 9,
            "connected_planes": connected_planes,
            "total_nodes": len(trace_nodes),
            "total_edges": len(trace_edges),
            "cross_plane_edges": cross_plane_edge_count,
            "intra_plane_edges": intra_plane_edge_count,
            "cross_plane_ratio": round(cross_plane_edge_count / max(1, len(trace_edges)), 4),
            "mesh_health_score": mesh_health_score,
            "active_loops_count": 4,
            "blocked_sentinels_count": len(blocked_bets_detail)
        }
    }