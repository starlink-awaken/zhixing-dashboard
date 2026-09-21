"""Refresh orchestrator — replaces the monolithic refresh.py.

This is the new entry point for data collection. It:
1. Loads previous data from current.json
2. Runs all registered collectors in parallel
3. Merges results into a single data blob
4. Validates against schema
5. Publishes to current.json and renders the HTML page
"""

from __future__ import annotations

import copy
import json
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

# Ensure dashboard dir is on path
APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))

from collectors.base import DataCollector, CollectionError
from collectors.registry import CollectorRegistry, get_registry, COLLECTORS
from models.schema import validate_data

# Import all collectors to trigger registration
import collectors.portfolio  # noqa: F401
import collectors.workflow  # noqa: F401
import collectors.resident  # noqa: F401
import collectors.scheduler  # noqa: F401
import collectors.compute  # noqa: F401
import collectors.references  # noqa: F401
import collectors.orca  # noqa: F401
import collectors.multica  # noqa: F401
import collectors.ruflo  # noqa: F401
import collectors.reference_cell  # noqa: F401
import collectors.environment  # noqa: F401
import collectors.documents  # noqa: F401
import collectors.catalog  # noqa: F401
import collectors.strategy  # noqa: F401

# Paths
CURRENT = APP / "current.json"
SEED = APP / "seed.json"
PAGE = APP / "index.html"
REFRESH_LOCK = APP / "refresh.lock"

log = logging.getLogger("orchestrator")


class RefreshOrchestrator:
    """Orchestrates data collection and page generation."""

    def __init__(self, registry: CollectorRegistry | None = None, max_workers: int = 5):
        self.registry = registry or get_registry()
        self.max_workers = max_workers

    def load_previous(self) -> dict:
        """Load previous data from current.json or seed."""
        if CURRENT.exists():
            try:
                return json.loads(CURRENT.read_text(encoding="utf-8"))
            except Exception as exc:
                log.warning("Failed to load current.json: %s", exc)
        if SEED.exists():
            try:
                return json.loads(SEED.read_text(encoding="utf-8")).get("data", {})
            except Exception as exc:
                log.warning("Failed to load seed.json: %s", exc)
        return {}

    def run_collectors(self) -> list[tuple[str, dict | None, str | None]]:
        """Run all collectors in parallel."""
        collectors = self.registry.all()
        results: list[tuple[str, dict | None, str | None]] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {pool.submit(c.run): c.name for c in collectors}
            for future in as_completed(futures):
                results.append(future.result())
        return results

    def merge_results(self, previous: dict, results: list[tuple[str, dict | None, str | None]]) -> dict:
        """Merge collector results into the data blob."""
        data = copy.deepcopy(previous)
        states = data.setdefault("source_states", {})
        values = data.setdefault("live_sources", {})

        for name, value, error in results:
            if error or value is None:
                states[name] = {
                    "status": "UNAVAILABLE",
                    "error": error,
                    "observed_at": datetime.now(timezone.utc).isoformat(),
                }
            else:
                states[name] = {
                    "status": "OK",
                    "observed_at": datetime.now(timezone.utc).isoformat(),
                }
                values[name] = value
                # Also project to top-level for backward compat
                data[name] = value

        data["generated_at"] = datetime.now(timezone.utc).isoformat()
        return data

    def validate(self, data: dict) -> list[str]:
        """Validate data against schema. Returns list of errors."""
        return validate_data(data)

    def render(self, data: dict, template_path: Path | None = None) -> str:
        """Render the HTML page with embedded data and UI scripts."""
        template_path = template_path or (APP / "template.html")
        template = template_path.read_text(encoding="utf-8")

        # Compute metadata
        result_state = self._compute_result_state(data)
        source_refs = self._compute_source_refs(data)
        data.setdefault("metadata", {})["result_state"] = result_state
        data["metadata"]["source_refs_publication"] = source_refs

        # Encode data
        encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

        # Concatenate UI scripts
        ui_files = [
            "data_access.js", "ui_extensions.js", "strategy_ui.js", "workbench_ui.js",
            "panoramic_ui.js", "next_ui.js", "topology_ui.js", "mof_ui.js", "ecosystem_ui.js",
        ]
        ui_parts: list[str] = []
        for fname in ui_files:
            fpath = APP / fname
            if fpath.exists():
                ui_parts.append(fpath.read_text().replace("</script", "<\\/script"))
        ui = "\n".join(ui_parts)

        # Replace placeholders
        result = template
        result = result.replace("__SNAPSHOT_JSON__", encoded)
        result = result.replace("__OBSERVED_AT__", data.get("observed_at", "unknown"))
        result = result.replace("__LEDGER_SHA__", data.get("portfolio", {}).get("ledger_sha256", "unknown"))
        result = result.replace("__RESULT_STATE__", result_state)
        result = result.replace("__SOURCE_REFS__", source_refs)
        if ui:
            result = result.replace("</body>", "<script>" + ui + "</script>\n</body>")

        return result

    def publish(self, data: dict, page_path: Path | None = None) -> None:
        """Publish data to current.json and render HTML."""
        page_path = page_path or (APP / "index.html")

        # Write current.json
        CURRENT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        # Render and write HTML
        html = self.render(data)
        page_path.write_text(html, encoding="utf-8")

    def refresh(self) -> dict:
        """Run a full refresh cycle. Returns the data blob."""
        started = time.monotonic()
        previous = self.load_previous()
        results = self.run_collectors()
        data = self.merge_results(previous, results)
        errors = self.validate(data)
        if errors:
            log.warning("Schema validation warnings: %s", errors)
        elapsed = time.monotonic() - started
        log.info("Refresh complete in %.1fs with %d sources", elapsed, len(results))
        return data

    @staticmethod
    def _compute_result_state(data: dict) -> str:
        """Compute overall result state from source health."""
        states = data.get("source_states", {})
        if not states:
            return "UNKNOWN"
        failed = sum(1 for s in states.values() if s.get("status") == "UNAVAILABLE")
        total = len(states)
        if failed == 0:
            return "OBSERVED"
        elif failed < total / 3:
            return "PARTIAL"
        elif failed < total * 2 / 3:
            return "DEGRADED"
        else:
            return "UNAVAILABLE"

    @staticmethod
    def _compute_source_refs(data: dict) -> str:
        """Compute source references string."""
        states = data.get("source_states", {})
        refs = []
        for name, state in sorted(states.items()):
            status = state.get("status", "UNKNOWN")
            refs.append(f"{name}:{status}")
        return ", ".join(refs)


def main():
    """CLI entry point."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    orch = RefreshOrchestrator()
    data = orch.refresh()
    print(json.dumps({"status": "ok", "sources": len(data.get("source_states", {}))}))


if __name__ == "__main__":
    main()
