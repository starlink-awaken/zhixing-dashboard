"""Legacy collector wrapper — wraps existing probe functions from refresh.py.

This allows us to migrate incrementally: the new orchestrator can run
the existing probes through this wrapper while we migrate each one to
a dedicated Collector class.
"""

from __future__ import annotations

import sys
from pathlib import Path

from collectors.base import DataCollector, CollectionError

# Add dashboard dir to path so we can import refresh
APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))


class LegacyProbeCollector(DataCollector):
    """Wraps an existing probe function from refresh.py."""

    def __init__(self, probe_name: str, **kwargs):
        self._probe_name = probe_name
        super().__init__()

    @property
    def name(self) -> str:
        return self._probe_name

    def collect(self) -> dict:
        """Import refresh.py and call the probe function."""
        try:
            import refresh
            probe_fn = getattr(refresh, f"probe_{self._probe_name}", None)
            if probe_fn is None:
                raise CollectionError(self.name, f"probe_{self._probe_name} not found")
            result = probe_fn()
            if result is None:
                raise CollectionError(self.name, "probe returned None")
            return result
        except CollectionError:
            raise
        except Exception as exc:
            raise CollectionError(self.name, str(exc), exc)


def register_legacy_collectors() -> None:
    """Register all legacy probe collectors."""
    from collectors.registry import COLLECTORS

    probe_names = [
        "portfolio", "workflow", "resident", "scheduler", "references",
        "orca", "multica", "ruflo", "reference_cell",
        "environment_evidence", "documents", "catalog", "strategy", "compute",
    ]

    for name in probe_names:
        # Skip if already registered as a native collector
        if any(n == name for n, _, _ in COLLECTORS):
            continue
        COLLECTORS.append((name, LegacyProbeCollector, {"probe_name": name}))


# Auto-register on import
register_legacy_collectors()
