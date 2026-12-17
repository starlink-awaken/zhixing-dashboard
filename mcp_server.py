#!/usr/bin/env python3
"""0-Dependency Standard Model Context Protocol (MCP) Server for Zhixing Dashboard V5.0.

Exposes the Observatory knowledge graph (5700+ entities, 6400+ edges), sovereign governance
status, 7 physical evidence ledgers, and compliance rules to AI Agents via standard JSON-RPC 2.0 stdio.
Protocol specification: MCP 2024-11-05.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

from observatory_query import SnapshotStore, QueryError
import live_server

STORE = SnapshotStore(APP_DIR / "current.json")


def _format_mcp_response(data: Any, is_error: bool = False) -> Dict[str, Any]:
    if isinstance(data, (dict, list)):
        text = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        text = str(data)
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


def handle_get_panorama(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Get global governance & sovereignty panorama."""
    try:
        index = STORE.load()
        res = index.query("agent/panorama", {})
        data = res.get("data", {})
        return _format_mcp_response({
            "service": "zhixing-agent-panorama",
            "version": "V5.0",
            "entities_known": data.get("entities_known"),
            "edges_known": data.get("edges_known"),
            "mesh_summary": data.get("mesh_summary"),
            "live_loops": data.get("live_loops"),
            "sovereign_planes": data.get("sovereign_planes"),
            "reading_guide": data.get("reading_guide"),
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to query panorama: {e}", is_error=True)


def handle_query_entity(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Query exact details of an entity by ID with smart kind prefix fallback."""
    entity_id = arguments.get("entity_id")
    if not entity_id or not isinstance(entity_id, str):
        return _format_mcp_response("entity_id is required", is_error=True)
    try:
        index = STORE.load()
        candidates = [entity_id]
        if ":" not in entity_id:
            for prefix in ("bet", "scene_card", "gate", "rule", "capability", "spec", "project", "run", "document"):
                candidates.append(f"{prefix}:{entity_id}")
        last_error = None
        for candidate in candidates:
            try:
                res = index.query("entity", {"id": candidate})
                if res.get("data"):
                    return _format_mcp_response(res["data"])
            except QueryError as qe:
                last_error = qe
        return _format_mcp_response(f"Entity query error: {last_error.code if last_error else 'ENTITY_NOT_OBSERVED'}", is_error=True)
    except Exception as e:
        return _format_mcp_response(f"Failed to query entity: {e}", is_error=True)


def handle_search_observatory(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Search entities across the observatory knowledge graph."""
    q = arguments.get("q", "")
    kind = arguments.get("kind")
    limit = str(min(50, max(1, int(arguments.get("limit", 10)))))
    params = {"limit": limit}
    if q:
        params["q"] = str(q)
    if kind:
        params["kind"] = str(kind)
    try:
        index = STORE.load()
        res = index.query("search", params)
        data = res.get("data", {})
        return _format_mcp_response({
            "total_matches": len(data.get("items", [])),
            "items": data.get("items", []),
            "cursor": data.get("cursor"),
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to search observatory: {e}", is_error=True)


def handle_trace_lineage(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Trace upstream/downstream causal dependency chain with smart prefix fallback."""
    entity_id = arguments.get("entity_id")
    if not entity_id or not isinstance(entity_id, str):
        return _format_mcp_response("entity_id is required", is_error=True)
    direction = str(arguments.get("direction", "both"))
    depth = str(arguments.get("depth", 1))
    try:
        index = STORE.load()
        candidates = [entity_id]
        if ":" not in entity_id:
            for prefix in ("bet", "scene_card", "gate", "rule", "capability", "spec", "project", "run", "document"):
                candidates.append(f"{prefix}:{entity_id}")
        last_error = None
        for candidate in candidates:
            try:
                res = index.query("lineage", {"id": candidate, "direction": direction, "depth": depth})
                if res.get("data"):
                    return _format_mcp_response(res["data"])
            except QueryError as qe:
                last_error = qe
        return _format_mcp_response(f"Lineage trace error: {last_error.code if last_error else 'ENTITY_NOT_OBSERVED'}", is_error=True)
    except Exception as e:
        return _format_mcp_response(f"Failed to trace lineage: {e}", is_error=True)


def handle_get_value_summary(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Get real physical value metrics & evidence ledger summary."""
    try:
        sources = live_server.DEFAULT_SOURCES
        result = live_server.collect_logs(sources, limit=10, source="all")
        return _format_mcp_response({
            "value_summary": result.get("value_summary", {}),
            "recent_events_sample": result.get("events", [])[:5],
            "total_sources_observed": len(result.get("sources", [])),
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to get value summary: {e}", is_error=True)


def handle_get_compliance_status(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Query current legal next actions, hard-stop blockers, and active governance barriers."""
    try:
        index = STORE.load()
        next_actions = index.query("agent/next-actions", {}).get("data", {})
        controls = index.query("controls", {}).get("data", {})
        return _format_mcp_response({
            "mandatory_compliance_sequence": next_actions.get("reading_guide"),
            "active_controls": controls,
            "governance_hard_stop_policy": "不可逆操作、误写主仓、盲目重试、无法恢复强制硬停拦截",
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to query compliance status: {e}", is_error=True)


def handle_read_governed_document(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Read registered document lines with integrity proof."""
    document_id = arguments.get("document_id")
    if not document_id or not isinstance(document_id, str):
        return _format_mcp_response("document_id is required", is_error=True)
    start_line = int(arguments.get("start_line", 1))
    max_lines = min(200, max(1, int(arguments.get("max_lines", 80))))
    try:
        lib_root = Path.home() / "Documents/@学习进化/_archive/基建架构-织星系统文档库/织星主权智能操作系统文档库"
        matched_file = None
        for p in lib_root.glob(f"**/*{document_id}*"):
            if p.is_file():
                matched_file = p
                break
        if not matched_file:
            for p in lib_root.glob("**/*.yaml"):
                if p.is_file() and p.stat().st_size < 1_000_000:
                    try:
                        content = p.read_text(encoding="utf-8")
                        if f"document_id: {document_id}" in content or f"contract_id: {document_id}" in content or f"bundle_id: {document_id}" in content:
                            matched_file = p
                            break
                    except Exception:
                        continue
        if not matched_file:
            return _format_mcp_response(f"Document {document_id} not found in registered library", is_error=True)

        lines = matched_file.read_text(encoding="utf-8").splitlines()
        slice_lines = lines[start_line - 1 : start_line - 1 + max_lines]
        import hashlib
        doc_sha = hashlib.sha256(matched_file.read_bytes()).hexdigest()
        return _format_mcp_response({
            "document_id": document_id,
            "path": str(matched_file),
            "sha256": doc_sha,
            "start_line": start_line,
            "end_line": start_line + len(slice_lines) - 1,
            "total_lines": len(lines),
            "complete": len(slice_lines) == len(lines),
            "content": "\n".join(slice_lines),
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to read document: {e}", is_error=True)


def handle_submit_proposal(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Submit an intent proposal to the dashboard sandbox for sovereign adjudication."""
    from proposals_store import ProposalStore
    store = ProposalStore()
    agent_id = str(arguments.get("agent_id", "mcp-agent"))
    proposal_type = str(arguments.get("proposal_type", "general"))
    title = str(arguments.get("title", "未命名提案"))
    description = str(arguments.get("description", ""))
    payload = arguments.get("payload") or {}
    try:
        doc = store.submit(
            agent_id=agent_id,
            proposal_type=proposal_type,
            title=title,
            description=description,
            payload=payload
        )
        return _format_mcp_response({
            "status": "submitted",
            "proposal": doc,
            "message": "提案已存入待审议池，等待Principal主权裁决。"
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to submit proposal: {e}", is_error=True)


def handle_list_proposals(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """List proposals currently in the dashboard sandbox."""
    from proposals_store import ProposalStore
    store = ProposalStore()
    status = arguments.get("status")
    limit = int(arguments.get("limit", 20))
    try:
        proposals = store.list_proposals(status=status, limit=limit)
        return _format_mcp_response({
            "proposals": proposals,
            "total": len(proposals)
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to list proposals: {e}", is_error=True)


def handle_get_health_radar(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate nonagonal plane health scores and active drift detection."""
    from health_radar import HealthRadarEngine
    try:
        radar = HealthRadarEngine()
        return _format_mcp_response(radar.evaluate())
    except Exception as e:
        return _format_mcp_response(f"Failed to evaluate health radar: {e}", is_error=True)


def handle_ask_copilot(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Ask Sovereign Copilot a grounded question using local AetherForge + RAG."""
    from copilot_service import SovereignCopilot
    query = arguments.get("query")
    if not query:
        return _format_mcp_response("query is required", is_error=True)
    model = arguments.get("model")
    try:
        copilot = SovereignCopilot()
        res = copilot.ask(str(query), model=model)
        return _format_mcp_response(res)
    except Exception as e:
        return _format_mcp_response(f"Failed to consult copilot: {e}", is_error=True)



def handle_auto_heal(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Auto-draft self-healing proposals for active drifts and submit to review desk."""
    from auto_healer import AutoHealer
    try:
        drift_id = arguments.get("drift_id")
        healer = AutoHealer()
        res = healer.heal(drift_id=drift_id)
        return _format_mcp_response(res)
    except Exception as e:
        return _format_mcp_response(f"Failed to execute auto heal: {e}", is_error=True)


def handle_list_bos_services(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """List and inspect BOS services across the workspace ecosystem."""
    from bos_gateway import BOSGateway
    try:
        gw = BOSGateway()
        domain = arguments.get("domain")
        status = arguments.get("status")
        query = arguments.get("query")
        limit = int(arguments.get("limit", 50))
        svcs = gw.list_services(domain=domain, status=status, query=query, limit=limit)
        return _format_mcp_response({
            "services": svcs,
            "total_matched": len(svcs),
            "summary": gw.get_domains_summary()
        })
    except Exception as e:
        return _format_mcp_response(f"Failed to list BOS services: {e}", is_error=True)


def handle_get_tokenomics(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Get sovereign compute tokenomics, cloud cost parity savings, and independence metrics."""
    from tokenomics_engine import TokenomicsEngine
    try:
        eng = TokenomicsEngine()
        return _format_mcp_response(eng.get_stats())
    except Exception as e:
        return _format_mcp_response(f"Failed to get tokenomics: {e}", is_error=True)


def handle_get_swarm_topology(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Get living multi-agent swarm topology, active roles, and interaction graph."""
    from swarm_telemetry import SwarmTelemetry
    try:
        tel = SwarmTelemetry()
        return _format_mcp_response(tel.get_topology())
    except Exception as e:
        return _format_mcp_response(f"Failed to get swarm topology: {e}", is_error=True)

TOOLS = {
    "zhixing_auto_heal": {
        "description": "消费九维健康雷达检出的 Active Drift，自动起草精准自愈修复提案并推送到智能体意图审议台",
        "inputSchema": {
            "type": "object",
            "properties": {
                "drift_id": {"type": "string", "description": "可选的指定漂移 ID (如 drift-01)，为空则处理所有未修复漂移"}
            }
        },
        "handler": handle_auto_heal,
    },
    "zhixing_list_bos_services": {
        "description": "查询与探索工作区全量 BOS 协议服务契约列表（支持按 5 大主域过滤及关键词检索，覆盖 320+ 端点）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "主域过滤 (governance, memory, analysis, persona, capability, compute, swarm)"},
                "status": {"type": "string", "description": "服务状态 (active, disabled)"},
                "query": {"type": "string", "description": "搜索关键词"},
                "limit": {"type": "integer", "description": "返回上限，默认 50"}
            }
        },
        "handler": handle_list_bos_services,
    },
    "zhixing_get_tokenomics": {
        "description": "获取本地 AetherForge 主权算力经济学计量（实时统计 Token 流量、对标商业云 GPT-4o / Claude 3.5 的累计成本节省额与 100% 主权自给率）",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": handle_get_tokenomics,
    },
    "zhixing_get_swarm_topology": {
        "description": "获取多智能体蜂群协同全息拓扑网态势图（展示Principal、编排总督、本地副驾、自愈守护者等智能体节点与通信因果拓扑）",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": handle_get_swarm_topology,
    },
    "zhixing_get_panorama": {
        "description": "获取知行主权智能操作系统 V5.0 全景治理与宏观态势（包括实体与边计数、4层控制环状态、九大主权意志面、算力与门禁状态）",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": handle_get_panorama,
    },
    "zhixing_query_entity": {
        "description": "精确查询知行知识图谱中的实体元数据（BET台账、场景卡、Gate门禁、代码模块、WorkPacket或运行态任务）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "实体全局唯一标识，如 BET-Y1Q4-T7-03, scene-inbox-to-decision, gate:A1, doc:2026-09-07-agent-os-foundation",
                }
            },
            "required": ["entity_id"],
        },
        "handler": handle_query_entity,
    },
    "zhixing_search_observatory": {
        "description": "全空间跨领域检索实体（支持按关键词与类型过滤，如 bet, scene_card, spec, gate, rule, capability, metric）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "搜索关键词"},
                "kind": {"type": "string", "description": "过滤实体类型 (bet, scene_card, spec, gate, rule, capability, metric, project)"},
                "limit": {"type": "integer", "description": "返回条目上限 (1-50)，默认 10"},
            },
        },
        "handler": handle_search_observatory,
    },
    "zhixing_trace_lineage": {
        "description": "追溯指定实体的因果关联上下游链条与拓扑依赖（防止跨模块修改破坏既有依赖）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "起始实体唯一标识"},
                "direction": {"type": "string", "enum": ["upstream", "downstream", "both"], "description": "追溯方向，默认 both"},
                "depth": {"type": "integer", "enum": [1, 2], "description": "追溯深度 (1 或 2)，默认 1"},
            },
            "required": ["entity_id"],
        },
        "handler": handle_trace_lineage,
    },
    "zhixing_get_value_summary": {
        "description": "获取物理真实业务价值指标（950.0 分钟净节省时间、Principal主权裁决结果、152 个 PR 交付吞吐、336 次 PASW 硬停拦截）",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": handle_get_value_summary,
    },
    "zhixing_get_compliance_status": {
        "description": "查询当前智能体工作区法定合规动作、门禁基线与硬停红线规则（不可逆操作、误写主仓、重复执行拦截）",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": handle_get_compliance_status,
    },
    "zhixing_read_governed_document": {
        "description": "安全受管读取知行文档库权威文档（带 SHA-256 完整性验证与行号区间限制，防篡改）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string", "description": "受管文档 ID，如 ZX-OBS-VISION-BET-002"},
                "start_line": {"type": "integer", "description": "起始行号 (1-indexed)，默认 1"},
                "max_lines": {"type": "integer", "description": "最大读取行数 (1-200)，默认 80"},
            },
            "required": ["document_id"],
        },
        "handler": handle_read_governed_document,
    },
    "zhixing_submit_proposal": {
        "description": "向全景驾驶舱沙箱提交意图提案（场景卡晋级、BET阻断自愈、架构漂移修复或知识经验结晶），等待Principal主权裁决",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_id": {"type": "string", "description": "提报智能体身份标识"},
                "proposal_type": {"type": "string", "enum": ["scene_card_promotion", "bet_unblock", "drift_patch", "knowledge_note", "general"], "description": "提案类型"},
                "title": {"type": "string", "description": "提案简短标题"},
                "description": {"type": "string", "description": "提案详细说明与依据"},
                "payload": {"type": "object", "description": "结构化负荷数据（关联实体ID、拟修改字段、Diff草稿等）"}
            },
            "required": ["proposal_type", "title"]
        },
        "handler": handle_submit_proposal,
    },
    "zhixing_list_proposals": {
        "description": "查询全景驾驶舱待审或已裁决提案列表",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["pending", "approved", "rejected", "amended"], "description": "过滤状态，默认全部"},
                "limit": {"type": "integer", "description": "返回上限 (1-50)，默认 20"}
            }
        },
        "handler": handle_list_proposals,
    },
    "zhixing_get_health_radar": {
        "description": "获取九维主权意志面动态体检雷达与主动漂移探测结果（含红黄绿异常项与一键自愈建议）",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": handle_get_health_radar,
    },
    "zhixing_ask_copilot": {
        "description": "通过本地 AetherForge 主权大模型 + Hybrid RAG 向知行副驾咨询治理、拓扑、因果或安全策略",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "咨询问题"},
                "model": {"type": "string", "description": "可选模型 (默认 qwen-3.8-27b，备选 coder-precise)"}
            },
            "required": ["query"]
        },
        "handler": handle_ask_copilot,
    },
}


def main():
    sys.stdout.reconfigure(line_buffering=True)
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method")

        if req_id is None and method != "notifications/initialized":
            continue

        if method == "initialize":
            res = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "zhixing-observatory-mcp",
                        "version": "5.0.0",
                    },
                },
            }
            sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")

        elif method == "notifications/initialized":
            pass

        elif method == "tools/list":
            tools_list = []
            for name, item in TOOLS.items():
                tools_list.append({
                    "name": name,
                    "description": item["description"],
                    "inputSchema": item["inputSchema"],
                })
            res = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_list}}
            sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")

        elif method == "tools/call":
            params = req.get("params", {})
            name = params.get("name")
            arguments = params.get("arguments", {})
            if name in TOOLS:
                try:
                    result = TOOLS[name]["handler"](arguments)
                    res = {"jsonrpc": "2.0", "id": req_id, "result": result}
                except Exception as ex:
                    res = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": _format_mcp_response(f"Tool execution failed: {ex}", is_error=True),
                    }
            else:
                res = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Tool '{name}' not found"},
                }
            sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")

        else:
            res = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method '{method}' not found"},
            }
            sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
