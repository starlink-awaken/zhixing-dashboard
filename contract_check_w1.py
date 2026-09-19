#!/usr/bin/env python3
"""Wave-1 data-contract checks for zhixing :43191 (read-only)."""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

APP = Path("/Users/xiamingxing/.local/share/zhixing-dashboard")
PAGE = Path("/Users/xiamingxing/Documents/学习进化/基建架构/织星主权智能操作系统文档库/40-验收与运营/Agent体系全景总览-2026-09-08.html")
BASE = "http://127.0.0.1:43191"


def get_json(url: str):
    with urllib.request.urlopen(url, timeout=8) as resp:
        return resp.status, json.loads(resp.read().decode())


def main() -> int:
    failures = []
    current = json.loads((APP / "current.json").read_text())
    html = PAGE.read_text(encoding="utf-8", errors="replace")
    match = re.search(r'<script id="snapshot" type="application/json">(.*?)</script>', html, re.S)
    if not match:
        failures.append("PAGE missing snapshot embed")
        page_data = {}
    else:
        page_data = json.loads(match.group(1))

    # 1) generation sync
    if current.get("generation_id") != page_data.get("generation_id"):
        failures.append(
            f"generation mismatch CURRENT={current.get('generation_id')} PAGE={page_data.get('generation_id')}"
        )

    # 2) result_state dynamic + consistent
    rs_meta = (current.get("metadata") or {}).get("result_state")
    rs_page_meta = (page_data.get("metadata") or {}).get("result_state")
    fm = re.search(r"^result_state:\s*(\S+)", html, re.M)
    rs_fm = fm.group(1) if fm else None
    if rs_meta not in {"observed", "partial", "degraded"}:
        failures.append(f"invalid metadata.result_state={rs_meta!r}")
    if rs_meta != rs_page_meta or rs_meta != rs_fm:
        failures.append(f"result_state drift meta={rs_meta} page_meta={rs_page_meta} frontmatter={rs_fm}")
    if "2026-09-08-agent-os-dashboard-snapshot.json" in html.split("source_refs", 1)[-1][:300]:
        failures.append("stale seed source_refs still present")

    # 3) catalog API
    try:
        status, body = get_json(f"{BASE}/api/v1/catalog")
        counts = (body.get("data") or {}).get("counts") or {}
        if status != 200:
            failures.append(f"catalog status={status}")
        if not counts.get("projects") or not counts.get("bos_services"):
            failures.append(f"catalog counts empty: {counts}")
    except Exception as exc:
        failures.append(f"catalog API error: {exc}")

    # 4) panorama same-generation
    try:
        status, body = get_json(f"{BASE}/__panorama_data__")
        if status != 200:
            failures.append(f"panorama status={status}")
        if body.get("source") != "current.json":
            failures.append(f"panorama source={body.get('source')!r} expected current.json")
        if body.get("generation_id") != current.get("generation_id"):
            failures.append("panorama generation drift vs CURRENT")
    except Exception as exc:
        failures.append(f"panorama API error: {exc}")

    # 5) health exposes drift fields
    try:
        status, body = get_json(f"{BASE}/health")
        if "code_drift" not in body:
            failures.append("health missing code_drift")
    except Exception as exc:
        failures.append(f"health error: {exc}")

    if failures:
        print("FAIL")
        for item in failures:
            print(" -", item)
        return 1
    print("OK")
    print(
        json.dumps(
            {
                "generation_id": current.get("generation_id"),
                "result_state": rs_meta,
                "catalog_projects": counts.get("projects"),
                "catalog_bos": counts.get("bos_services"),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
