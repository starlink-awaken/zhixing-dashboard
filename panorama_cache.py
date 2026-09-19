#!/usr/bin/env python3
"""Pre-compute panorama data for fast endpoint serving."""
import importlib.util
import json
import os
import time
from pathlib import Path

OUT = Path("/Users/xiamingxing/.local/share/zhixing-dashboard/panorama_cache.json")

def compute():
    os.chdir("/Users/xiamingxing/Workspace")
    spec = importlib.util.spec_from_file_location("pc", "/Users/xiamingxing/Workspace/bin/panorama/panorama-collect.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    p = m.build_payload()
    embed = {
        "generated_at": p.get("generated_at", ""),
        "knowledge_health": p.get("knowledge_health", {}),
        "knowledge_growth": p.get("knowledge_growth", {}),
        "experience_network": {
            "total": p.get("experience_network", {}).get("total", 0),
            "nodes": p.get("experience_network", {}).get("nodes", [])[:15],
            "top_connected": p.get("experience_network", {}).get("top_connected", [])
        },
        "skill_inventory": {
            "total": p.get("skill_inventory", {}).get("total", 0),
            "by_scope": p.get("skill_inventory", {}).get("by_scope", {}),
            "skills": p.get("skill_inventory", {}).get("skills", [])[:20]
        },
        "experience_graph": p.get("experience_graph", {}),
        "memory_dual_track": {
            "raw_count": p.get("memory_dual_track", {}).get("raw_count", 0),
            "recent_raw": p.get("memory_dual_track", {}).get("recent_raw", [])
        },
        "knowledge_inbound": p.get("knowledge_inbound", [])[:10],
        "decision_proposals": p.get("decision_proposals", {}),
        "recent_features": p.get("recent_features", {}),
        "service_keeper": p.get("service_keeper", {}).get("services", {}),
        # Scene System 运行态 (v3 场景卡 / 信号轮询 / 旅程执行 / 连接器 / 卫生)
        "scene_cards": p.get("scene_cards", {}),
        "signal_poller": p.get("signal_poller", {}),
        "journey_executions": p.get("journey_executions", {}),
        "journeys": {
            "total": p.get("journeys", {}).get("total", 0),
            "journeys": p.get("journeys", {}).get("journeys", [])[:60],
        },
        "connectors": p.get("connectors", {}),
        "remote_hygiene": p.get("remote_hygiene", {}),
        "bos_verifier": p.get("bos_verifier", {}),
    }
    OUT.write_text(json.dumps(embed, ensure_ascii=False))
    return embed

if __name__ == "__main__":
    t0 = time.time()
    data = compute()
    print(f"Computed in {time.time()-t0:.1f}s, {len(json.dumps(data))} bytes")
