"""Documents collector — reads document registry."""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

APP = Path(__file__).resolve().parent.parent
WORKSPACE = Path("/Users/xiamingxing/Workspace")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@register("documents", timeout=30)
class DocumentsCollector(DataCollector):

    name = "documents"

    def collect(self) -> dict:
        docs_dir = WORKSPACE / "docs"
        documents = []

        if docs_dir.is_dir():
            for md_file in sorted(docs_dir.rglob("*.yaml")):
                try:
                    import yaml
                    data = yaml.safe_load(md_file.read_text(encoding="utf-8"))
                    if isinstance(data, dict) and data.get("schema", "").startswith("zx-"):
                        documents.append({
                            "id": data.get("id") or data.get("doc_id"),
                            "title": data.get("title", md_file.stem),
                            "schema": data.get("schema"),
                            "approval_state": data.get("approval_state", "draft"),
                            "owner": data.get("owner"),
                            "path": str(md_file.relative_to(WORKSPACE)),
                        })
                except Exception:
                    continue

            # Cap at 500 docs
            documents = documents[:500]

        return {
            "state": "OBSERVED",
            "documents": documents,
            "total": len(documents),
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        return isinstance(data.get("documents"), list)
