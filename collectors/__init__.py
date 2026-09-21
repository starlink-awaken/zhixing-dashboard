"""Data collectors for the Zhixing dashboard.

Each collector is responsible for gathering data from a specific source
(filesystem, API, subprocess) and returning a validated dict.
"""

from collectors.base import DataCollector, CollectionError
from collectors.legacy import LegacyProbeCollector, register_legacy_collectors
from collectors.registry import COLLECTORS, CollectorRegistry, get_registry

# Auto-register legacy collectors on import
register_legacy_collectors()

__all__ = [
    "DataCollector",
    "CollectionError",
    "LegacyProbeCollector",
    "register_legacy_collectors",
    "COLLECTORS",
    "CollectorRegistry",
    "get_registry",
]
