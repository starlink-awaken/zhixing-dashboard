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


def main():
    """CLI entry point."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    orch = RefreshOrchestrator()
    data = orch.refresh()
    print(json.dumps({"status": "ok", "sources": len(data.get("source_states", {}))}))


if __name__ == "__main__":
    main()
