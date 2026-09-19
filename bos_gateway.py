#!/usr/bin/env python3
"""
bos_gateway.py — 原生 BOS 协议网关与全域服务注册反射引擎 (BOS Protocol Gateway & Registry Reflector)

对齐工作区 SSOT 原则 (bos-uri-domain-standard.md):
- 5 主域: memory, governance, analysis, persona, capability
- 扩展域: compute, swarm, omo
- 提供全域服务反射、URI 解析、驾驶舱原生服务调度与沙箱探针测试
"""

from __future__ import annotations
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import urllib.request
import urllib.error

logger = logging.getLogger("bos_gateway")

WORKSPACE_ROOT = Path(" /Users/<user>/Workspace")
AGORA_SERVICES_PATH = WORKSPACE_ROOT / "projects/agora/etc/bos-services.yaml"
CAPABILITY_PROVIDERS_PATH = WORKSPACE_ROOT / ".omo/_truth/registry/capability-providers.yaml"

# 驾驶舱原生提供的 BOS 服务定义
NATIVE_OBSERVATORY_SERVICES: List[Dict[str, Any]] = [
    {
        "uri": "bos://governance/observatory/query",
        "domain": "governance",
        "package": "zhixing-observatory",
        "action": "query",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "知行驾驶舱全景状态与快照查询中枢 (支持 entities, timeline, gates, circuit-breakers 等)",
        "inputs": {"operation": "string", "params": "dict?"},
        "version": "6.0.0"
    },
    {
        "uri": "bos://governance/observatory/proposals",
        "domain": "governance",
        "package": "zhixing-observatory",
        "action": "proposals/manage",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "智能体意图提报与审议台状态管理 (支持提报提案、列表检索与状态追踪)",
        "inputs": {"action": "list|submit", "proposal": "dict?"},
        "version": "6.0.0"
    },
    {
        "uri": "bos://governance/observatory/adjudicate",
        "domain": "governance",
        "package": "zhixing-observatory",
        "action": "proposals/adjudicate",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "Principal主权意图裁决通道 (支持 approved/rejected/withdrawn 裁决并固化凭据)",
        "inputs": {"id": "string", "verdict": "approved|rejected", "reviewer_note": "string?"},
        "version": "6.0.0"
    },
    {
        "uri": "bos://governance/observatory/auto-heal",
        "domain": "governance",
        "package": "zhixing-observatory",
        "action": "health/auto-heal",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "Active Drift 自动起草与自愈提案生成器 (根据九维健康漂移一键生成修复意图)",
        "inputs": {"drift_id": "string?"},
        "version": "6.0.0"
    },
    {
        "uri": "bos://analysis/observatory/health-radar",
        "domain": "analysis",
        "package": "zhixing-observatory",
        "action": "health/radar",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "九维主权意志面动态体检雷达评估 (覆盖 9 维度综合评分、漂移项与自愈建议)",
        "inputs": {},
        "version": "6.0.0"
    },
    {
        "uri": "bos://analysis/observatory/evolution-diff",
        "domain": "analysis",
        "package": "zhixing-observatory",
        "action": "evolution/diff",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "快照时光机与代际演进 Diff 对比器 (支持基线对比、实体/关系/价值增量)",
        "inputs": {"baseline": "previous|initial"},
        "version": "6.0.0"
    },
    {
        "uri": "bos://compute/observatory/copilot",
        "domain": "compute",
        "package": "zhixing-observatory",
        "action": "copilot/ask",
        "kind": "bridge",
        "status": "active",
        "transport": "aetherforge_local",
        "description": "本地主权副驾问答与 RAG 检索中枢 (直连本地 AetherForge 端口 8000)",
        "inputs": {"question": "string", "context_window": "int?"},
        "version": "6.0.0"
    },
    {
        "uri": "bos://compute/observatory/tokenomics",
        "domain": "compute",
        "package": "zhixing-observatory",
        "action": "tokenomics/stats",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "主权算力经济学计量与商业云 API 成本抵扣统计 (统计本地 Token 与美元/人民币节省额)",
        "inputs": {},
        "version": "6.0.0"
    },
    {
        "uri": "bos://swarm/observatory/topology",
        "domain": "swarm",
        "package": "zhixing-observatory",
        "action": "swarm/topology",
        "kind": "service",
        "status": "active",
        "transport": "internal",
        "description": "多智能体蜂群协同全息拓扑网态势感知 (实时收集活跃 Agent、工作树锁状态与通信图)",
        "inputs": {},
        "version": "6.0.0"
    }
]


class BOSGateway:
    """BOS 协议网关与全域服务反射器"""

    def __init__(self, agora_path: Path = AGORA_SERVICES_PATH):
        self.agora_path = Path(agora_path)
        self._services_cache: Optional[List[Dict[str, Any]]] = None
        self._last_loaded_time = 0.0

    def get_all_services(self, refresh: bool = False) -> List[Dict[str, Any]]:
        """获取所有可用 BOS 服务 (包含原生驾驶舱服务与工作区注册服务)"""
        now = time.time()
        if not refresh and self._services_cache is not None and (now - self._last_loaded_time < 60.0):
            return self._services_cache

        services: List[Dict[str, Any]] = list(NATIVE_OBSERVATORY_SERVICES)
        external_count = 0

        # 从 agora bos-services.yaml 解析外部真实服务
        if self.agora_path.exists():
            try:
                import yaml
                with open(self.agora_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                if isinstance(data, dict) and "services" in data:
                    for item in data["services"]:
                        if isinstance(item, dict) and "uri" in item:
                            services.append({
                                "uri": item.get("uri"),
                                "domain": item.get("domain", self._extract_domain(item.get("uri", ""))),
                                "package": item.get("package", "agora"),
                                "action": item.get("action", ""),
                                "kind": item.get("kind", "service"),
                                "status": item.get("status", "active"),
                                "transport": item.get("transport", "stdio"),
                                "description": item.get("description", ""),
                                "version": "agora-live"
                            })
                            external_count += 1
            except Exception as e:
                logger.warning("Failed to load agora bos-services.yaml: %s", e)

        # 加载 capability-providers 中的 compute route
        if CAPABILITY_PROVIDERS_PATH.exists():
            try:
                import yaml
                with open(CAPABILITY_PROVIDERS_PATH, "r", encoding="utf-8") as f:
                    cap_data = yaml.safe_load(f)
                if isinstance(cap_data, dict):
                    cp = cap_data.get("compute_plane", {})
                    if cp.get("route_uri"):
                        services.append({
                            "uri": cp.get("route_uri"),
                            "domain": "compute",
                            "package": "aetherforge",
                            "action": "infer",
                            "kind": "bridge",
                            "status": "active",
                            "transport": cp.get("runtime", "omlxc"),
                            "description": "本地主权算力推理网关 (AetherForge + omlxc)",
                            "version": "2.0.0"
                        })
            except Exception as e:
                logger.warning("Failed to load capability-providers.yaml: %s", e)

        self._services_cache = services
        self._last_loaded_time = now
        return services

    def list_services(self, domain: Optional[str] = None, status: Optional[str] = None,
                      query: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """按过滤条件检索服务列表"""
        all_svcs = self.get_all_services()
        results = []
        q = query.lower().strip() if query else None
        d = domain.lower().strip() if domain else None
        s = status.lower().strip() if status else None

        for svc in all_svcs:
            if d and svc.get("domain", "").lower() != d:
                continue
            if s and svc.get("status", "").lower() != s:
                continue
            if q:
                searchable = f"{svc.get("uri", "")} {svc.get("description", "")} {svc.get("package", "")}".lower()
                if q not in searchable:
                    continue
            results.append(svc)
            if len(results) >= limit:
                break
        return results

    def get_service(self, uri: str) -> Optional[Dict[str, Any]]:
        """精确查找指定 URI 的服务契约"""
        for svc in self.get_all_services():
            if svc.get("uri") == uri:
                return svc
        return None

    def get_domains_summary(self) -> Dict[str, Any]:
        """获取各域服务分布与健康统计"""
        svcs = self.get_all_services()
        domains_count: Dict[str, int] = {}
        transports_count: Dict[str, int] = {}
        for s in svcs:
            dom = s.get("domain", "other")
            domains_count[dom] = domains_count.get(dom, 0) + 1
            tr = s.get("transport", "other")
            transports_count[tr] = transports_count.get(tr, 0) + 1

        return {
            "total_services": len(svcs),
            "native_observatory_services": len(NATIVE_OBSERVATORY_SERVICES),
            "domains": domains_count,
            "transports": transports_count,
            "refreshed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self._last_loaded_time))
        }

    def resolve_and_invoke(self, uri: str, payload: Optional[Dict[str, Any]] = None,
                           query_engine: Any = None) -> Dict[str, Any]:
        """
        BOS 调用中枢：
        - 若属于驾驶舱原生服务 (bos://.../observatory/...)，直接分派到 query_engine 或对应模块
        - 若属于外部服务，返回沙箱探针执行结果
        """
        t0 = time.time()
        payload = payload or {}
        uri = uri.strip()

        # 检查是否原生服务
        native = next((s for s in NATIVE_OBSERVATORY_SERVICES if s["uri"] == uri), None)
        if native:
            action = native["action"]
            try:
                if action == "query":
                    op = payload.get("operation", "summary")
                    p = payload.get("params", {})
                    data = query_engine.query(op, p)
                elif action == "proposals/manage":
                    from proposals_store import ProposalStore
                    store = ProposalStore()
                    if payload.get("action") == "submit":
                        p = payload.get("proposal", {})
                        data = store.submit(
                            agent_id=p.get("agent_id", "bos_agent"),
                            proposal_type=p.get("proposal_type", "general"),
                            title=p.get("title", ""),
                            description=p.get("description", ""),
                            payload=p.get("payload", {})
                        )
                    else:
                        data = {"proposals": store.list_proposals(status=payload.get("status"), limit=payload.get("limit", 50))}
                elif action == "proposals/adjudicate":
                    data = query_engine.query("proposals/adjudicate", payload)
                elif action == "health/radar":
                    data = query_engine.query("health/radar", payload)
                elif action == "evolution/diff":
                    data = query_engine.query("evolution/diff", payload)
                elif action == "copilot/ask":
                    data = query_engine.query("copilot/ask", payload)
                elif action == "health/auto-heal":
                    from auto_healer import AutoHealer
                    data = AutoHealer().heal(drift_id=payload.get("drift_id"))
                elif action == "tokenomics/stats":
                    from tokenomics_engine import TokenomicsEngine
                    data = TokenomicsEngine().get_stats()
                elif action == "swarm/topology":
                    from swarm_telemetry import SwarmTelemetry
                    data = SwarmTelemetry().get_topology()
                elif action == "proposals/manage" and query_engine is None:
                    from proposals_store import ProposalStore
                    store = ProposalStore()
                    data = {"proposals": store.list_proposals(limit=payload.get("limit", 50))}
                elif action == "health/radar" and query_engine is None:
                    from health_radar import HealthRadarEngine
                    data = HealthRadarEngine().evaluate()
                elif query_engine is not None:
                    data = query_engine.query(action, payload)
                else:
                    data = {"message": f"Native service {uri} acknowledged"}

                latency_ms = round((time.time() - t0) * 1000, 2)
                return {
                    "uri": uri,
                    "status": "success",
                    "latency_ms": latency_ms,
                    "target_type": "native_observatory_service",
                    "result": data
                }
            except Exception as e:
                return {
                    "uri": uri,
                    "status": "error",
                    "latency_ms": round((time.time() - t0) * 1000, 2),
                    "error": str(e)
                }

        # 外部服务沙箱探针
        svc = self.get_service(uri)
        if not svc:
            return {
                "uri": uri,
                "status": "not_found",
                "error": f"BOS URI not registered: {uri}"
            }

        latency_ms = round((time.time() - t0) * 1000, 2)
        return {
            "uri": uri,
            "status": "probe_acknowledged",
            "latency_ms": latency_ms,
            "target_type": "workspace_federated_service",
            "metadata": {
                "domain": svc.get("domain"),
                "package": svc.get("package"),
                "transport": svc.get("transport"),
                "action": svc.get("action"),
                "status": svc.get("status")
            },
            "sandbox_probe": {
                "admission": "granted",
                "simulated_execution": True,
                "input_payload": payload,
                "message": f"Successfully resolved contract for {uri} via transport [{svc.get("transport")}]."
            }
        }

    def _extract_domain(self, uri: str) -> str:
        m = re.match(r"^bos://([^/]+)/", uri)
        return m.group(1) if m else "other"


if __name__ == "__main__":
    gw = BOSGateway()
    summary = gw.get_domains_summary()
    print("BOS Gateway Summary:", json.dumps(summary, indent=2, ensure_ascii=False))
    native_svcs = gw.list_services(limit=5)
    print("Sample Services:", [s["uri"] for s in native_svcs])
